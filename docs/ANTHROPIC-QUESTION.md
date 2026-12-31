# Question to Anthropic

Send this before Job Hunter is public, with the account that has the Claude plan. Support chat: <https://support.claude.com>. Keep the answer.

**Subject:** May a free, open source local app run the user's own Claude Code?

Hello,

I'm a student building Job Hunter, a free, open source program (AGPL-3.0) that helps people look for jobs. It runs only on the user's own computer. There is no server, no account and no payment.

For its writing steps, it starts the official Claude Code that the user installed and signed in to themselves, unmodified, with `claude -p`. My program never offers a Claude login of its own, and never sees, stores or passes on login details. Requests go straight from the user's Claude Code to Anthropic, and count toward that user's own plan. Users start the job search and can switch automatic writing on or off. With it on, requests run in the background while they are away, usually about six for each new job.

Your legal and compliance page says developers may not route requests through Free, Pro, Max or Ultra plan credentials on behalf of their users. It also says a user may sign in to the unmodified Claude Code binary with their own subscription.

1. Is this use allowed with a user's Pro or Max plan?
2. Does it matter that some requests run in the background, without a click for each one?
3. If it isn't allowed as it is, what would I have to change?
4. May the setup page say "Works with Claude Code", in plain text and without your logo?

Thank you!
