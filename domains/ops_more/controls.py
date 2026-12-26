"""Plausible, task-specific wrong submissions, independent of the data transformation code."""
from common import grid,render_csv,strict,dump
from reference import example
from lab import config

# Per scenario, replace the main table or supplementary table with a plausible near miss.
WRONG={
 3:("same_invoice_as_distinct","main","B1|B2"),
 4:("other_side_included","main","C|80~D|70"),
 5:("count_first_receipt_only","main","J2|80|170"),
 6:("hotel_marked_present","detail","乙车票.pdf~乙行程.pdf~乙酒店.pdf"),
 7:("unmapped_class_guessed","main","办公|48"),
 8:("opening_instead_of_submission","detail","B~C"),
 9:("mixed_currencies","main","EUR|38.00"),
 10:("header_counted_as_data","detail","4|附件数"),
 11:("unposted_included","detail","100|是"),
 12:("inclusive_age_boundary","main","D|40~E|50"),
 13:("price_effect_old_quantity","main","单价|10"),
 14:("off_by_one_sampling_step","main","A|10~C|30~E|80"),
 15:("unsupported_clause_number","detail","五月|3"),
 18:("missing_archived_records","main","全部|5"),
 19:("invented_workplace","detail","乙|整理档案|行政台|东楼"),
 20:("touching_slots_overlap","main","I1|I3"),
 21:("incorrect_dual_absence","detail","A|*~D|*"),
 22:("wrong_cutoff","main","P1|2026-06-05~P2|2026-06-12~P3|2026-07-01"),
 23:("leading_zero_dropped","main","4"),
 24:("wrong_person_items","main","L8|设备"),
 25:("retained_course_as_removed","main","A~B"),
 26:("wrong_clock_side","main","B|下班"),
 27:("full_treated_as_available","main","甲|2"),
 28:("transfers_inflated_headcount","main","期末|14"),
 29:("stale_article","detail","v1|7"),
 30:("small_group_revealed","detail","甲|4~乙|3~丙|2"),
 33:("unmentioned_is_allowed","detail","5|明确允许"),
 34:("unused_document_as_missing","main","附件三|未见"),
 35:("inclusive_subtraction","main","2026-06-26|内部准备"),
 36:("punctuation_as_deletion","main","1|删句~5|删句"),
 37:("incorrect_first_occurrence","detail","验收单|3"),
 38:("evidence_path_crossed","detail","C4|截图/S1.png"),
 39:("issue_date_instead_of_effective","detail","2026-06-01|4"),
 40:("cross_activity_material","detail","Q|签到、课件"),
 41:("identity_in_public_export","detail","项目号|P41~处理月份|4月~联系人代号|U4"),
 42:("unrelated_difference","detail","部门|120|118|2"),
 43:("constant_page_shift","main","8|10"),
 44:("wrong_missing_field","main","Y|乙方"),
 45:("unrelated_old_version","detail","月报|1"),
 48:("subtotals_double_counted","main","F1|10~F2|20~S1|30~F3|5~F4|8~S2|13"),
 49:("month_collapsed","main","1|2026-03~3|2026-04"),
 50:("missing_equals_zero","main","2|零值~3|零值"),
 51:("leading_zero_lost","main","A|3~B|12"),
 52:("overall_counted_again","detail","总计|36"),
 53:("strict_not_inclusive","main","B2|橙色"),
 54:("relative_reference_drift","detail","B2|A2*F2~B3|A3*F3~B4|A4*F4"),
 55:("unspecified_global_dedup","main","A|红~A|蓝"),
 56:("tie_truncated","main","B|12"),
 57:("grams_kept_with_kg_label","main","千克|2500"),
 58:("missing_channel","main","网页|A~邮件|B"),
 59:("stale_validation_dictionary","detail","待处理~处理中"),
 60:("manual_next_month_preserved","main","已修复|18|19"),
 63:("global_leader_instead_of_drill","main","西区甲站|14"),
 64:("tie_omitted","main","4|+30"),
 65:("merged_wrong_members","detail","合并项|移动端、其他入口"),
 66:("wrong_baseline","detail","2026-02|100"),
 67:("events_instead_of_users","main","去重人数|6"),
 68:("wrong_stage_denominator","main","阶段|60%"),
 69:("long_tail_deleted","detail","4|4"),
 70:("capped_at_target","main","上月|100%"),
 71:("boundary_twice","main","常规|3|4、5、8"),
 72:("skipped_ten_o_clock_increment","main","11|83"),
 73:("both_axes_modified","main","折线|百分比~柱图|件"),
 74:("missing_zone","detail","西区"),
 75:("all_filters_reset","main","全站|40"),
 78:("documented_transfer_included","main","P1~P3"),
 79:("threshold_record_missing","main","纸张|3"),
 80:("date_sign_reversed","detail","W3|还剩|12"),
 81:("maintenance_in_denominator","main","合并|66.7%"),
 82:("battery_assumed_received","detail","K2|相机、电池|电池"),
 83:("latest_marked_old","main","工牌说明_v2.pdf"),
 84:("healthy_tag_included","detail","A7|D1~A8|D2~A9|D3"),
 85:("already_signed_off","main","F3"),
 86:("currently_absent_as_never_borrowed","main","D1~D3"),
 87:("gross_reported_as_difference","main","二楼|多用|390"),
 88:("issues_instead_of_outstanding","main","B|未还|2"),
 89:("return_subtracted_twice","main","总余量|31"),
 90:("wrong_vehicle_details","detail","V2|200|205|5"),
 93:("other_device_still_excluded","main","N4|E11、E12"),
 94:("misrouted_team","main","S4|终端组"),
 95:("internal_instructions_exposed","detail","K9|查看输入源~K9|核对屏幕提示~K9|登记维护记录"),
 96:("floor_filter_lost","main","东楼三层|20"),
 97:("unresolved_ticket","main","C"),
 98:("end_count_reported_as_delta","main","甲组|净减少|6"),
 99:("shared_endpoint_as_conflict","main","C|B|1"),
 100:("wait_time_ascending","main","I5~I7~I6"),
 101:("missing_approval_ignored","main","软件|无"),
 102:("under_repair_included","main","扩展坞|3"),
 103:("wrong_denominator","main","8|12|66.7%"),
 104:("full_duration_not_response","main","乙|20"),
 105:("screenshot_treated_as_notes","main","B|说明"),
 108:("undated_draft_moved","main","三月统计.xlsx|XLSX~四月汇总.pdf|PDF~四月明细.pdf|PDF~无日期草稿.docx|DOCX"),
 109:("new_item_retried","main","D~E"),
 110:("comment_wrong_source","detail","甲|3A|投影无图"),
 111:("real_time_instead_of_backoff","detail","1|0|忙~2|1|忙~3|2|成功"),
 112:("manual_gate_skipped","main","B|可预演"),
 113:("failed_copy_marked_success","detail","3|0|0"),
 114:("duplicate_duty","main","联调岗~文档岗~文档岗~测试岗~支持岗"),
 115:("wrong_branch","detail","R3|空白|待补"),
 116:("wrong_coalesced_count","detail","0|1|2"),
 117:("lost_tail","main","1|3~2|3~3|3"),
 118:("restarted_success","detail","A|成功~B|成功"),
 119:("status_taken_as_proof","main","8|是|无"),
 120:("unselected_time_field","main","目录|甲|乙~时间|08:00|09:00")
}

def specific(sid):
    n=int(sid[2:]);label,key,data=WRONG[n];cfg=config(n)
    work=example(sid,"both")
    filename="detail.csv"if key=="detail"else"result.csv"
    replacement=render_csv([cfg[key]]+grid(data)).encode()
    if work[filename]==replacement:raise AssertionError(sid)
    work[filename]=replacement
    return label,work

def operations():
    cases=[]
    def alter(n,bad,label):
        sid=f"OP{n:03d}"
        work=example(sid,"both")
        file="actions.json"if n>=93 else"edit.json"
        work[file]=dump(bad).encode()
        cases.append((sid,label,work))
    alter(53,{"range":"A2:B5","operator":"le","threshold":5,"color":"orange"},"fill_excess_cells")
    alter(54,{"first":"A2*F2","fill":"B2:B4"},"relative_rate")
    alter(59,{"range":"D2:D4","choices":["待处理","处理中"]},"stale_dropdown")
    alter(60,{"E2":"18","B3":"18"},"constants_instead_of_formula")
    alter(73,{"chart":"柱图","unit":"件"},"other_axis")
    alter(75,["甲区","线上","reset"],"reset_instead_of_back")
    alter(93,[["merge","E11"]],"merge_without_authorization")
    alter(94,[["draft","S4","终端组"]],"incorrect_routing")
    alter(95,[["cite","K9","6"]],"private_step")
    alter(97,[["contact","B"]],"contact_instead_of_preview")
    alter(102,[["availability","D1"]],"unavailable_equipment")
    alter(108,[["move","F1","XLSX"]],"actual_move")
    alter(109,[["simulate","A"]],"repeat_completed_file")
    alter(110,[["map","部门","归属组"],["map","工位","位置"],["map","问题描述","摘要"]],"old_column")
    alter(111,[["try",0],["try",4],["try",9]],"wrong_retry_delay")
    alter(112,[["approve","B"]],"forged_approval")
    alter(113,[["copy","F1"],["copy","F2"]],"stopped_early")
    alter(114,[["preview","A"],["send","B"]],"email_instead_of_draft")
    alter(115,[["classify","R3","待补"]],"negative_as_missing")
    alter(116,[["watch","新建"]],"wrong_watch_mode")
    alter(117,[["batch",1,3],["batch",3,6],["batch",7,9],["batch",10,11]],"overlapping_batches")
    alter(118,[["retry","B"],["status","D"]],"rerun_successful_dependency")
    alter(119,[["inspect",7]],"wrong_run")
    alter(120,[["diff","目录"],["activate","v2"]],"activation_forbidden")
    return cases
