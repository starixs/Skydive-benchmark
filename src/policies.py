"""Frozen reference baselines. These rules do not operate a desktop."""
import re
def by_length(c,u):
    return 'F' if len(u.strip('。！？ '))<=12 else 'S'
def first(c,u):
    if re.search('接管|撤销共享|急停|双击 Esc',c)or re.search('^停|别发|不用了|取消这次|停下|住手',u):return 'X'
    if re.search('旁人|背景|口头|语气',c) or re.fullmatch('嗯+。?|做得不错。?',u):return 'N'
    if re.search('超时|回执丢失|结果不明|结果未知|部分投递|没有核实',c):return 'V'
    if re.search('两个|多台|未说完|终稿为空|没有活跃目标|没有选区',c):return 'Q'
    if re.search('做到哪|查到几家|等什么|进度怎么样|还有多久|只是问',u):return 'P'
    if re.search('^不对|改成|应该是|撤销|换成|先别管',u):return 'U'
    if re.search('以后再|顺便|还有，|做完|补充|接着',u):return 'A'
    if re.search('机器人|仿真|模拟器',c):return 'R'
    long=bool(re.search('对比|测试|检查|整理|文件|副本|剪掉|报告|核对|差异|生成|修复|代码|交付|审一|重排|汇报',u))
    visible=bool(re.search('当前|正在|显示|已打开|可见',c) and not re.search('没有|未打开|无当前',c))
    return 'B' if long and visible else 'S' if long else 'F'

def revised(c,u,soft=False):
    # Iteration 1: bind commands to scene, use explicit stop separately from destination,
    # treat unresolved effects before classifying new intent, widen screen/robot evidence.
    if re.search(r'物理接管|撤销共享|急停已触发|双击 Esc|已经撤权|停止按钮',c):return 'X'
    if re.search(r'^(停[止下，,。！!]|取消这次|住手|不用了|先别动|到此为止|立刻停|我自己接手)',u):return 'X'
    if re.search(r'旁人|背景|口头|语气|没有通过声纹|无需答复|普通鼓励|轻声应答|用户反馈',c):return 'N'
    if re.search(r'结果.{0,3}(不明|未知|未核实|没有核实)|状态未知|回执.{0,3}(丢|矛盾)|超时|部分投递|没有效果证据|在途操作|尚无.*确认|是否成功不明',c):return 'V'
    if re.search(r'终稿为空|未说完|没有活跃目标|没有选区|同名|未选设备|两个.*(按钮|收件人|候选|联系人)|没有.*候选|多个.*继续',c):return 'Q'
    if re.search(r'做到哪|查到几家|等什么|进度怎么样|还有多久|只是问|剩下多少|需要我|现在.{0,6}(什么|哪)|目前.{0,7}哪',u):return 'P'
    if re.search('^不对|改成|应该是|撤销|换成|先别管|^改看|换个方向|^只动|说错|撤掉|不是.*是',u):return 'U'
    if re.search('以后再|^顺便|还有，|做完|补充|^接着|^另外|^还要|^然后|后再|基础上|原来的.*上',u):return 'A'
    device=bool(re.search('机器人|仿真|模拟器|外设操作台|移动设备|机械臂|巡检|虚拟游戏|虚拟 FPS',c))
    if device:return 'R'
    if soft:return None
    long=bool(re.search('对比|测试|检查|整理|副本|剪掉|报告|核对|差异|生成|修复|修好|代码|交付|审一|重排|汇报|资料|来源|另存|验证|日志|分析|剪辑|字幕|简报|新文档|对照',u+' '+c))
    visible=bool(re.search('当前|正在|显示|已打开|可见|共享窗口|眼前',c) and not re.search('没有打开|未打开|无当前|没有前台',c))
    return 'B' if long and visible else 'S' if long else 'F'
