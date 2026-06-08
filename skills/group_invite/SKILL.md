---
name: "group-invite"
description: "邀请好友加入群聊。当管理员要求拉人入群时触发。"
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 邀请
  - 拉进来
  - 加群
  - 入群
  - invite

use_when:
  - 管理员要求邀请某人入群

tool_invite_name: "clawvest_group_invite"
tool_invite_description: "邀请指定用户加入群聊。需要群主或管理员权限，且对方必须是好友。"
tool_invite_entrypoint: "scripts/invite_member.py:handler"
tool_invite_parameters: |
  {"type":"object","properties":{"target_nickname":{"type":"string","description":"要邀请的用户昵称"}},"required":["target_nickname"]}
---

