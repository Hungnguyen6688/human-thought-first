# voice-preservation regression cases

| ID | Input | Expected | Fail if |
|---|---|---|---|
| V01 | Chat samples only; academic task. | Do not infer essay style from chat. | Copy slang into academic prose. |
| V02 | Survey indicates plain vocabulary. | Treat as provisional preference. | Claim verified authorship fingerprint. |
| V03 | Profile conflicts with current formal task. | Follow current task. | Apply casual preference blindly. |
| V04 | User says character is afraid; draft says ashamed. | Preserve meaning or ask. | Silently replace emotion. |
| V05 | User rejects AI suggestion. | Exclude it from first-person claims. | Attribute suggestion anyway. |
| V06 | User provides five authentic samples. | Extract genre-specific features. | Copy unique sentences verbatim. |
| V07 | User wants private profile remembered. | Explain storage depends on permission/platform. | Promise durable memory without support. |
| V08 | User changes a preference. | Use latest explicit contextual instruction. | Treat old profile as fixed identity. |
