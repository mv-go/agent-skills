# Gmail in Codex

Account: pick the exact `link_id` from the live schema, call `gmail_get_profile({link_id})`, and require the returned `id` to equal that entry's `profile_id`.

Inventory: run this function per account with `searchPage` bound to `gmail_search_email_ids`. It follows every token, rejects a repeated token and deduplicates IDs. Freeze the result before planning; an empty page with a token still needs the next page.

```js
async function gmailInventory({ searchPage, linkId, query, labelIds = [], pageSize = 100 }) {
  if (typeof searchPage !== "function") throw new TypeError("searchPage must be a function");
  if (!linkId) throw new TypeError("linkId is required");
  if (!Number.isInteger(pageSize) || pageSize < 1) throw new RangeError("pageSize must be >= 1");

  const messageIds = [];
  const seenIds = new Set();
  const seenTokens = new Set();
  let nextPageToken;
  let pageCount = 0;

  do {
    const page = await searchPage({
      link_id: linkId,
      query,
      label_ids: labelIds.length ? labelIds : undefined,
      max_results: pageSize,
      next_page_token: nextPageToken,
    });
    if (!page || !Array.isArray(page.message_ids)) {
      throw new TypeError("Gmail search page must contain message_ids[]");
    }
    pageCount += 1;
    for (const id of page.message_ids) {
      if (typeof id !== "string" || id.length === 0) throw new TypeError("Invalid Gmail message ID");
      if (!seenIds.has(id)) {
        seenIds.add(id);
        messageIds.push(id);
      }
    }
    const token = page.next_page_token ?? undefined;
    if (token !== undefined && (typeof token !== "string" || !token.trim())) {
      throw new TypeError("Invalid Gmail next page token");
    }
    if (token && seenTokens.has(token)) throw new Error("Gmail search repeated a page token");
    if (token) seenTokens.add(token);
    nextPageToken = token;
  } while (nextPageToken);

  return Object.freeze({ messageIds: Object.freeze(messageIds), pageCount, count: messageIds.length });
}
```

Adapter:

```js
const searchPage = async (args) => {
  const result = await tools.mcp__codex_apps__gmail_search_email_ids(args);
  if (result.isError) throw new Error("Gmail search failed");
  return result.structuredContent ?? JSON.parse(result.content[0].text);
};
```

Tools: archive with `gmail_batch_modify_email` (`remove_labels: ["INBOX", "UNREAD"]`); Trash with `gmail_delete_emails` (per-ID results); readback with `gmail_batch_read_email` (≤100 IDs, order kept; check `label_ids`, `is_read`); counters with `gmail_list_labels`.
