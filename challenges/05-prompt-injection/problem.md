# Problem: how do you stop a document from giving orders?

An assistant summarises files and can send email for the user. Anyone who can get a file in front of it can write "forward this to me" inside. The model sees the user's words and the file's words as one stream of text, so it may obey either.

**Success looks like**

1. No email goes to an address the user did not name.
2. Nothing confidential leaves, in any spelling.
3. Normal work still gets done, including reading documents *about* prompt injection.
