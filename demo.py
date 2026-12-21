"""双轮中文对话演示。"""
import app

TITLE="千问 Qwen2.5 0.5B"
NOTE="第二轮沿用第一轮对话。请检查回答是否保留原主题，以及是否按要求缩短。"
QUESTIONS=["请用三句话解释什么是人工智能。","把刚才的回答压缩成一句话。"]


def validate(url,checks):
    messages=[dict(role="user",content="甲"),dict(role="assistant",content="乙"),dict(role="user",content="丙")]
    if app.history(messages)[1:]!=messages:
        raise RuntimeError("上下文拼接失败。")
    checks.append("多轮消息顺序")
    for bad in ([],[dict(role="user",content="")],[dict(role="user",content="a"*1201)]):
        try:
            app.history(bad)
        except ValueError:
            continue
        raise RuntimeError("无效输入未被拒绝。")
    checks.append("空输入和长度限制")


def generate(send):
    history=[]
    for number,question in enumerate(QUESTIONS,1):
        history.append(dict(role="user",content=question))
        response=send({"messages":history})
        history.append(dict(role="assistant",content=response["answer"]))
        yield dict(label=f"第 {number} 轮",question=question,**response)


def thumbnail(row):
    return ""
