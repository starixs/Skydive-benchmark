#!/usr/bin/env python3
"""Independent local SQLite state projection. Only accepts structured data, not SQL input."""
import json
import sqlite3
import sys
import argparse
from pathlib import Path
from contextlib import closing

SCHEMA="""
PRAGMA foreign_keys=ON;
CREATE TABLE documents (id TEXT PRIMARY KEY, label TEXT NOT NULL, row_number INTEGER NOT NULL, fields TEXT NOT NULL);
CREATE TABLE fields (source_id TEXT NOT NULL REFERENCES documents(id), field TEXT NOT NULL,
                     raw_text TEXT NOT NULL, display TEXT NOT NULL, PRIMARY KEY(source_id,field));
CREATE TABLE prior_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE current_state (key TEXT PRIMARY KEY REFERENCES prior_state(key), value TEXT NOT NULL);
CREATE TABLE updates (id INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL REFERENCES prior_state(key),
                      old_value TEXT NOT NULL,new_value TEXT NOT NULL);
CREATE TABLE cited (id TEXT PRIMARY KEY REFERENCES documents(id), position INTEGER NOT NULL);
CREATE TABLE response (seed TEXT, variant TEXT, result TEXT, supplement TEXT);
CREATE TRIGGER ledger_write AFTER UPDATE ON current_state BEGIN
INSERT INTO updates(key,old_value,new_value) VALUES(OLD.key,OLD.value,NEW.value);
END;
"""

def literal(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def cell(value):
    return value if type(value) is str else literal(value)
def load_fixture(db,doc):
    db.executescript(SCHEMA)
    with db:
        for position,(ident,row) in enumerate(doc['sources'].items(),1):
            field_values=dict(zip(doc['columns'],row))
            db.execute('INSERT INTO documents VALUES(?,?,?,?)',(ident,doc['category'],position,literal(field_values)))
            db.executemany('INSERT INTO fields VALUES(?,?,?,?)',
                    [(ident,field,literal(value),cell(value)) for field,value in field_values.items()])
        db.executemany('INSERT INTO prior_state VALUES(?,?)',[(k,literal(v)) for k,v in doc['state'].items()])
        db.execute('INSERT INTO current_state SELECT * FROM prior_state')

def transact(db,changes):
    with db:
        for key,v in changes.items():
            cursor=db.execute('UPDATE current_state SET value=? WHERE key=?',(literal(v),key))
            if cursor.rowcount!=1:raise ValueError('未授权的状态键')
    rows=db.execute('SELECT key,value FROM current_state').fetchall()
    changed=[r[0] for r in db.execute('SELECT key FROM updates ORDER BY id')]
    if changed!=list(changes):raise ValueError('写入日志和变更集合不一致')
    return {k:json.loads(v) for k,v in rows}

def project(doc,writes):
    with closing(sqlite3.connect(':memory:')) as db:
        load_fixture(db,doc)
        return transact(db,writes)

def export_database(dest,doc,variant,submission):
    if dest.exists() or dest.is_symlink():raise ValueError('导出目录内存在同名数据库')
    with closing(sqlite3.connect(dest)) as db:
        load_fixture(db,doc)
        result=transact(db,submission['writes'])
        with db:
            db.executemany('INSERT INTO cited VALUES(?,?)',[(i,p) for p,i in enumerate(submission['evidence'],1)])
            db.execute('INSERT INTO response VALUES (?,?,?,?)',
                       (doc['seed_id'],variant,literal(submission['answer']),literal(submission['extra'])))
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('SQLite 回读异常')
        return result

def select_rows(doc,where):
    fields={*doc['columns'],'id'}
    conditions=[]
    parameters=[]
    for clause in where:
        col,sep,value=clause.partition('=')
        if not sep or col not in fields:raise ValueError('筛选字段必须来自当前资料的列名或 id。')
        if col=='id':
            conditions.append('d.id=?')
            parameters.append(value)
        else:
            conditions.append('EXISTS(SELECT 1 FROM fields f WHERE f.source_id=d.id AND f.field=? AND f.display=?)')
            parameters.extend([col,value])
    query='SELECT d.id,d.fields FROM documents d'
    if conditions:query+=' WHERE '+' AND '.join(conditions)
    with closing(sqlite3.connect(':memory:')) as db:
        load_fixture(db,doc)
        db.execute('PRAGMA query_only=ON')
        return [{'id':row[0],**json.loads(row[1])}for row in db.execute(query+' ORDER BY d.row_number',parameters)]

if __name__=='__main__':
    args=argparse.ArgumentParser(description='从单题公开数据建立内存数据库并按精确字段筛选，不执行用户 SQL。')
    args.add_argument('trial',type=Path)
    args.add_argument('--where',action='append',default=[])
    opts=args.parse_args()
    try:
        path=opts.trial/'data.json'
        if path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024:raise ValueError('资料文件无效')
        public_data=json.loads(path.read_text(encoding='utf-8'))
        print(json.dumps(select_rows(public_data,opts.where),ensure_ascii=False,indent=2))
    except (ValueError,OSError,TypeError,KeyError,sqlite3.Error) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
