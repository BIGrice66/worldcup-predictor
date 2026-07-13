exports.handler = async (event) => {
  if (event.httpMethod !== 'POST') {
    return { statusCode: 405, body: 'Method Not Allowed' };
  }

  const { question } = JSON.parse(event.body);
  if (!question || question.trim().length < 3) {
    return { statusCode: 400, body: JSON.stringify({ error: '问题太短' }) };
  }

  const resp = await fetch('https://api.deepseek.com/chat/completions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${process.env.DEEPSEEK_KEY}`,
    },
    body: JSON.stringify({
      model: 'deepseek-chat',
      messages: [{
        role: 'user',
        content: `分析这个预测问题，提取两个对立的选项。返回纯JSON格式：{"option0":"选项A","option1":"选项B"}

问题：${question.trim()}

规则：
- 如果是比赛对阵（如"X vs Y"），option0=X赢，option1=Y赢，不要加"赢"以外的多余文字
- 如果是是非问（如"X会Y吗"），option0=是，option1=否
- 如果是二选一（如"X还是Y"），option0=X，option1=Y
- 选项尽量简短，5个字以内
- 只返回JSON，不要其他任何内容`
      }],
      temperature: 0,
      max_tokens: 100
    })
  });

  const data = await resp.json();
  const content = data.choices?.[0]?.message?.content || '';

  try {
    const parsed = JSON.parse(content);
    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(parsed)
    };
  } catch (e) {
    return {
      statusCode: 500,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ error: 'AI解析失败，尝试缩短问题重试', raw: content })
    };
  }
};
