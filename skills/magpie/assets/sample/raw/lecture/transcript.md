# Fictional workshop about requests
**[0:43]** A request times out. That only tells us the client did not see the result.
**[1:27]** On our imaginary Juniper service an idempotency key identifies one requested change. If the response is lost, repeat the request with the same key and payload. The server can return the first result without doing the work twice.
**[1:58]** We store keys for ten minutes. A different payload using the same key is rejected.
