import maya.cmds as cmds

# 在两个驱动关节之间生成一个过渡关节，它的旋转会维持在两个骨骼的加权平均值（通常是50%），防止关节弯曲时皮肤生硬折叠
def avgJoint(drivers, weight=0.5):
    """
    create average joint between drivers

    Args:
        drivers (list): driver joints, the average joint will be parented to the first driver
        weight (float): weight blend between drivers

    Returns:
        avgJnt(str): average joint's name
    """

    # create average joint
    avgJnt = cmds.createNode('joint', name=drivers[0] + 'Avg')
    # snap to driver's position
    cmds.matchTransform(avgJnt, drivers[0], position=True)
    # do a temp orient constraint to get average orientation
    consNode = cmds.orientConstraint(drivers, avgJnt, maintainOffset=False)[0]
    cmds.setAttr(consNode + '.interpType', 2)
    cmds.setAttr('{}.{}W0'.format(consNode, drivers[0]), weight)
    cmds.setAttr('{}.{}W1'.format(consNode, drivers[1]), 1 - weight)
    # delete orient constraint node
    cmds.delete(consNode)
    # freeze transformation to bake the orientation to joint orient
    cmds.makeIdentity(avgJnt, apply=True, translate=True, rotate=True, scale=True)
    # parent to driver node
    cmds.parent(avgJnt, drivers[0])

    # do orient constraint to drive the avg joint
    consNode = cmds.orientConstraint(drivers, avgJnt, maintainOffset=False)[0]
    cmds.setAttr(consNode + '.interpType', 2)
    cmds.setAttr('{}.{}W0'.format(consNode, drivers[0]), weight)
    cmds.setAttr('{}.{}W1'.format(consNode, drivers[1]), 1 - weight)

    # return the average joint name
    return avgJnt


def addPushJoint(avgJnt, driverAxis='z', distanceAxis='y', scaleAxis='x', driverValue=60, distanceValue=5,
                   scaleValue=0.2):
    """
    add push joint to existing average joint

    Args:
        avgJnt (str): average joint's name
        driverAxis (str): driver rotation axis
        distanceAxis (str): pushing axis
        scaleAxis (str): scale axis
        driverValue (float): driver rotation maximum value
        distanceValue (float): maximum pushing value
        scaleValue (float): maximum scaling value

    Returns:
        pushJnt (str): push joint's name
    """

    # create push joint
    pushJntName = avgJnt.replace('Avg', 'AvgPush')
    pushJnt = cmds.createNode('joint', name=pushJntName)
    # 提取 Left 或 Right 用于 remap 节点的命名
    nameSide = 'Left' if 'Left' in avgJnt else 'Right'
    # 提取基础名称（去掉 Avg）用于 remap 节点
    baseName = avgJnt.replace('Avg', '')

    # snap to average joint position and freeze transformation
    cmds.matchTransform(pushJnt, avgJnt, position=True, rotation=True)
    cmds.makeIdentity(pushJnt, apply=True, translate=True, rotate=True, scale=True)
    cmds.parent(pushJnt, avgJnt)

    # add remap value node to drive the push distance
    remapDis = cmds.createNode('remapValue', name='remap' + baseName + 'Dis')

    # connect driver attr to remap node and set range
    cmds.connectAttr('{}.rotate{}'.format(avgJnt, driverAxis.upper()), remapDis + '.inputValue')
    cmds.setAttr(remapDis + '.inputMin', 0)
    cmds.setAttr(remapDis + '.inputMax', driverValue)
    cmds.setAttr(remapDis + '.outputMin', 0)
    cmds.setAttr(remapDis + '.outputMax', distanceValue)
    cmds.connectAttr(remapDis + '.outValue', '{}.translate{}'.format(pushJnt, distanceAxis.upper()))

    # 缩放节点
    remapScl = cmds.createNode('remapValue', name='remap' + baseName + 'Scl')

    # connect driver attr to remap node and set range
    cmds.connectAttr('{}.rotate{}'.format(avgJnt, driverAxis.upper()), remapScl + '.inputValue')
    cmds.setAttr(remapScl + '.inputMin', 0)
    cmds.setAttr(remapScl + '.inputMax', driverValue)
    cmds.setAttr(remapScl + '.outputMin', 1)
    cmds.setAttr(remapScl + '.outputMax', scaleValue)
    cmds.connectAttr(remapScl + '.outValue', '{}.scale{}'.format(pushJnt, scaleAxis.upper()))

    # return push joint's name
    return pushJnt

# 【配置基础数据】定义一个大字典，键（Key）是左侧的目标骨骼，值（Value）是它的驱动骨骼、配置权重以及是否需要生成挤压关节和对应的具体数值
avgJntInfo = {'JOLeftElbow1': {'driver': 'JOLeftUpperArm1',
                                    'weight': 0.5,
                                    'driverAxis': 'y',
                                    'distanceAxis': 'z',
                                    'scaleAxis': 'x',
                                    'driverValue': 60,
                                    'distanceValue': -8,
                                    'scaleValue': 0.2},

                # 手腕只做平均关节，不做挤压
                'JOLeftWrist1': {'driver': 'LeftElbow1Twist2',
                                    'weight': 0.5,
                                    'push': False},

                'JOLeftKnee1': {'driver': 'JOLeftUpperLeg1',
                                   'weight': 0.5,
                                   'driverAxis': 'z',
                                   'distanceAxis': 'y',
                                   'scaleAxis': 'x',
                                   'driverValue': 60,
                                   'distanceValue': 8,
                                   'scaleValue': 0.2},

                'JOLeftAnkle1': {'driver': 'LeftKnee1Twist2', 'weight': 0.5, 'push': False},
                'JOLeftBall1': {'driver': 'JOLeftAnkle1', 'weight': 0.5, 'push': False}
                }

# 【批量添加手指配置】通过两层嵌套循环，自动生成 5 根手指（大拇指到小拇指）的 3 个指节（根部、中部、指尖）的配置
for finger in ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']:
    for i in range(1, 4):          # 1、2、3
        jnt = 'JOLeft{}{}'.format(finger, i)

        if cmds.objExists(jnt):
            parentJnt = cmds.listRelatives(jnt, parent=True)[0]

            avgJntInfo.update({
                jnt: {
                    'driver': parentJnt,
                    'weight': 0.5,
                    'driverAxis': 'z',
                    'distanceAxis': 'y',
                    'scaleAxis': 'x',
                    'driverValue': 45,
                    'distanceValue': 1.5,
                    'scaleValue': 0.2
                }
            })

# ================= 核心执行循环 =================
# 遍历配置字典中的每一个关节项（jnt：目标关节，jntInfo：对应的参数字典）
for jnt, jntInfo in avgJntInfo.items():
    # 1. 创建左侧（Left）的平均关节
    avgJntLeft = avgJoint([jnt, jntInfo['driver']], weight=jntInfo['weight'])
    # 2. 自动做镜像处理：将名字中的 'Left' 替换为 'Right'，从而为右侧创建对应的平均关节
    avgJntRight = avgJoint([jnt.replace('Left', 'Right'),
                            jntInfo['driver'].replace('Left', 'Right')],
                            weight=jntInfo['weight'])
    # 3. 检查是否需要创建挤压关节（若字典中没写 'push'，默认返回 True）
    push = jntInfo.get('push', True)
    if push:
        # 为左侧创建挤压关节
        addPushJoint(avgJntLeft, driverAxis=jntInfo['driverAxis'], distanceAxis=jntInfo['distanceAxis'],
                       scaleAxis=jntInfo['scaleAxis'], driverValue=jntInfo['driverValue'],
                       distanceValue=jntInfo['distanceValue'], scaleValue=jntInfo['scaleValue'])
        # 为右侧创建挤压关节。注意：由于生物解剖的对称性，右侧的 distanceValue 传入了负值（-jntInfo['distanceValue']）以确保行为正确对称
        addPushJoint(avgJntRight, driverAxis=jntInfo['driverAxis'], distanceAxis=jntInfo['distanceAxis'],
                       scaleAxis=jntInfo['scaleAxis'], driverValue=jntInfo['driverValue'],
                       distanceValue=-jntInfo['distanceValue'], scaleValue=jntInfo['scaleValue'])
