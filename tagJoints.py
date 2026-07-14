import maya.cmds as cmds
import re


_SIDE_PATTERN = re.compile(r'^(Left|Right)(.*)', re.DOTALL)


def tagJoints(jnt):
    """
    解析关节名称，返回 (side_index, other_type)。
    剥离规则：有 JO 前缀时先去掉 JO，再检测 Left/Right，无 JO 前缀时直接检测 Left/Right
    """

    name = jnt

    # 去掉 JO 前缀（如果有）
    if name.startswith("JO"):
        name = name[2:]

    # 检测 Left / Right
    m = _SIDE_PATTERN.match(name)
    if m:
        side_index = 1 if m.group(1) == "Left" else 2
        other_type = m.group(2)
    else:
        # 无方向前缀 → Center 关节，side=0，保留完整剩余名称
        side_index = 0
        other_type = name

    return side_index, other_type


def tagJoint(jnt):
    """
    设置关节的 side / type / otherType 属性

    side 索引: 0=Center  1=Left  2=Right
    type 18  = 自定义（otherType 字符串）
    """
    side_index, other_type = tagJoints(jnt)

    if not other_type:
        cmds.warning("无法解析，跳过: {}".format(jnt))
        return

    cmds.setAttr(jnt + '.side',      side_index)
    cmds.setAttr(jnt + '.type',      18)
    cmds.setAttr(jnt + '.otherType', other_type, type='string')

    print("已标记: {:<35} side={} otherType={}".format(
        jnt, side_index, other_type))


# ── 执行入口 ─────────────────────────────────────────────────
def run():
    patterns = ['JO*', 'Left*', 'Right*']
    all_jnts = list({j for p in patterns
                       for j in (cmds.ls(p, type='joint') or [])})

    if not all_jnts:
        cmds.warning("场景中未找到符合命名规则的关节。")
    else:
        print("找到 {} 个关节，开始打标签…".format(len(all_jnts)))
        for j in sorted(all_jnts):
            tagJoint(j)
        print("完成！共处理 {} 个关节。".format(len(all_jnts)))
