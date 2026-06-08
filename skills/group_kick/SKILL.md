---
name: "group-kick"
description: "移除群成员。当群主或管理员要求踢出某成员时触发。"
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 踢出
  - 踢了
  - 移除
  - kick
  - 移出群聊

use_when:
  - 管理员要求踢出群成员
  - 需要移除违规成员

avoid_when:
  - 用户不是群主或管理员（无权限）

tool_kick_name: "clawvest_group_kick"
tool_kick_description: "踢出指定群成员。需要群主或管理员权限。"
tool_kick_entrypoint: "scripts/kick_member.py:handler"
tool_kick_parameters: |
  {"type":"object","properties":{"target_nickname":{"type":"string","description":"要踢出的成员昵称"},"reason":{"type":"string","description":"踢出原因"}},"required":["target_nickname"]}
---
