async () => {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), __TIMEOUT_MILLISECONDS__);
  try {
    const response = await fetch(__ENDPOINT__, {
      method: "POST",
      headers: {"content-type": "application/json"},
      body: JSON.stringify(__BODY__),
      signal: controller.signal,
    });
    const text = await response.text();
    if (!response.ok) return {error: `grok.com answered HTTP ${response.status}`, detail: text.slice(0, 500)};
    const results = text.trim().split("\n").filter(Boolean).map(line => JSON.parse(line).result || {});
    const conversation = results.map(result => result.conversation).find(Boolean);
    const modelResponse = results.map(result => result.response && result.response.modelResponse).filter(Boolean).pop();
    if (!modelResponse) return {error: "grok.com returned no model response", detail: text.slice(-500)};
    const metadata = modelResponse.requestMetadata || {};
    return {
      conversationId: conversation ? conversation.conversationId : null,
      model: modelResponse.model,
      mode: metadata.mode || null,
      effort: metadata.effort || null,
      message: modelResponse.message,
      xposts: (modelResponse.xposts || []).map(post => ({
        url: `https://x.com/${post.username}/status/${post.postId}`,
        username: post.username,
        name: post.name,
        createTime: post.createTime,
        viewCount: post.viewCount,
        text: post.text,
      })),
      webSearchResults: (modelResponse.webSearchResults || []).map(result => ({url: result.url, title: result.title})),
      streamErrors: modelResponse.streamErrors || [],
    };
  } catch (error) {
    return {error: `grok.com request failed: ${error}`};
  } finally {
    clearTimeout(timer);
  }
}
