import maya.cmds as cmds


def mirrorPushSettings(pushJnt):
    """
    mirror push joint's setting

    Args:
        pushJnt (str): left side push joint
    """
    # get input connections
    inputNodes = cmds.listConnections(pushJnt, source=True, destination=False, plugs=False, type='remapValue')

    if inputNodes:
        for remapNode in inputNodes:
            remapMirror = remapNode.replace('Left', 'Right')

            # get and set input max value
            val = cmds.getAttr(remapNode + '.inputMax')
            cmds.setAttr(remapMirror + '.inputMax', val)

            # get and set output max value
            val = cmds.getAttr(remapNode + '.outputMax')
            if 'Dis' in remapNode:
                val = -val
            cmds.setAttr(remapMirror + '.outputMax', val)


# get all left side push joints
pushJnts = cmds.ls('JOLeft*Push*', type='joint')
for jnt in pushJnts:
    mirrorPushSettings(jnt)
