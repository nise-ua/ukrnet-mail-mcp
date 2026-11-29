# Gmail capability research

Research date: 2026-11-28

Scope: current Gmail web/mail-product capabilities that matter when comparing an email plugin or client. Sources are limited to official Google Help and Google developer documentation. Availability varies by account type, administrator policy, plan, language, region, and platform; the most important restrictions are called out below.

## Executive summary

Gmail's comparison baseline is not just send/read/reply. Its strongest differentiators are a search-first information model, automated inbox classification, multi-label organization, deep Google Workspace integration, and increasingly broad Gemini assistance. A competing plugin/client should be evaluated on whether it preserves or improves these workflows without losing Gmail's native context, security controls, and cross-device behavior.

The most consequential comparison areas are:

1. **Find and triage:** advanced operators, filters, tabs/categories, labels, archive, snooze, stars, importance, and follow-up nudges.
2. **Compose efficiently:** scheduled send, reusable templates, signatures, Smart Compose/Reply, and Gemini drafting/refinement.
3. **Work in context:** conversation threads, Drive attachments and permission checks, Calendar/Tasks/Keep side-panel workflows, and attachment-to-Docs editing.
4. **Handle team and sensitive mail:** delegation, aliases/send-as, confidential mode, and Workspace-controlled security features.
5. **Extend and automate:** Gmail/Workspace add-ons, Apps Script, Gmail API, IMAP/SMTP, and dynamic/interactive email.

## Capability baseline

### 1. Inbox, navigation, and triage

- Gmail's default inbox can automatically classify messages into **Primary, Social, Promotions, Updates, and Forums**. Users can correct classification by moving mail between tabs, which helps Gmail learn; categories are fixed rather than user-defined. This is a meaningful native advantage over clients that offer only folders or a single chronological stream. [Gmail Help: inbox categories](https://support.google.com/mail/answer/3094499?hl=en)
- Gmail also offers Important-first, Unread-first, Starred-first, Priority Inbox, and **Multiple Inboxes**, the last of which creates sections from searches or labels. A competing product's “custom inbox” should be compared against these built-in layouts rather than only the default tabbed view. [Gmail Help: change inbox layout](https://support.google.com/mail/answer/18522?hl=en)
- Gmail uses **labels rather than folders** and allows multiple labels on one message. Filters can automatically apply labels or perform actions; users can also archive, star, snooze, delete, and mark messages for follow-up. A comparator should distinguish multi-dimensional labeling from one-location folder filing. [Gmail Help: organize and archive](https://support.google.com/mail/answer/9259770?hl=en)
- Gmail provides reminders or **nudges** for messages that may need a reply and sent messages that may need follow-up. These require conversation view and can be disabled. [Gmail Help: reply and follow-up reminders](https://support.google.com/mail/answer/6585?hl=en)
- Power users get broad keyboard control for composing, navigation, selection, labeling, moving, snoozing, archiving, and jumping among views. Gmail also supports customizable shortcuts after enabling the relevant advanced setting. [Gmail Help: keyboard shortcuts](https://support.google.com/mail/answer/6594?hl=en)

### 2. Search and retrieval

- Gmail supports composable search operators across sender/recipient, subject, labels, categories, state, dates, attachment types, size, message IDs, custom headers, archived/snoozed mail, and even Spam/Trash with `in:anywhere`. Search results can become filters. This is a major baseline for any client claiming faster retrieval. [Gmail Help: refine searches](https://support.google.com/mail/answer/7190?hl=en)
- Gemini can add natural-language retrieval and answers over mailbox content, including flight, package, reservation, and prior-email details. It can also load conventional Gmail searches for requests such as unread mail from a person/date range. Availability depends on account and plan. [Gmail Help: Gemini in Gmail](https://support.google.com/mail/answer/14355636?co=GENIE.Platform%3DDesktop&hl=en)
- Google's current feature matrix also documents **AI Overview in Gmail search**, which can answer natural-language questions above results, with plan/account and regional restrictions. [Gmail Help: Gemini feature availability](https://support.google.com/mail/answer/16831098?hl=en)

### 3. Reading and conversation management

- Gmail groups replies into conversations and uses thread-level interaction as the basis for reply/follow-up nudges. This makes thread fidelity, expansion/collapse, per-message actions, and quoted-content handling important in a client comparison. [Gmail Help: reply to messages](https://support.google.com/mail/answer/6585?hl=en)
- Conversation view can be disabled. Google documents that a conversation splits when its subject changes or it exceeds 100 messages; automated-message grouping also depends on sender, recipients, subject, reference headers, and recency. Clients need to preserve Gmail thread identifiers rather than infer threading only from visible subjects. [Gmail Help: conversation view](https://support.google.com/mail/answer/5900?hl=en)
- AI Overview conversation summaries can synthesize key points and replies in long threads and surface deadline-based reminders into Tasks/Calendar. Google documents this feature as available to work, school, and personal accounts globally in supported languages, provided smart features are enabled. Generated summaries can be inaccurate. [Gmail Help: AI Overview conversation summaries](https://support.google.com/mail/answer/16561387?co=GENIE.Platform%3DDesktop&hl=en)
- Received attachments can be downloaded or saved to Drive. Office attachments can be opened through Docs, Sheets, or Slides, creating a Drive copy that supports editing, sharing, version history, and real-time collaboration. [Gmail Help: open and download attachments](https://support.google.com/mail/answer/30719?co=GENIE.Platform%3DDesktop&hl=en)

### 4. Compose, send, and follow-up

- Gmail supports delayed delivery through **Schedule send**, including later editing/cancellation; Google documents a limit of 100 scheduled messages and notes delivery may occur a few minutes after the chosen time. [Gmail Help: schedule send](https://support.google.com/mail/answer/9214606?hl=en)
- Desktop Gmail supports reusable **templates**, including filter-driven automatic replies. Templates must first be enabled and are desktop-only. [Gmail Help: templates](https://support.google.com/mail/answer/14864208?hl=en)
- Gmail also provides signatures, send-as/alias support, undo send, formatting, attachments, inline images, and—on qualifying Workspace accounts—read receipts. These are baseline compose details worth checking explicitly rather than assuming feature parity. [Google Workspace Learning Center: start sending email](https://support.google.com/a/users/answer/9259846?hl=en)
- Gemini's **Help me write** can generate new drafts and refine existing text for tone, clarity, and length. Google says it may personalize drafts using relevant email and Drive context, with sources exposed to the user; access varies by plan, account, region, and language. [Gmail Help: draft with Gemini](https://support.google.com/mail/answer/13955415?hl=en)
- Gemini's wider Gmail side panel can draft replies, summarize threads, search mail, use Drive sources, organize messages, create Docs/Sheets, manage Tasks, and propose or create Calendar events. Some actions present confirmation or matching-email review, which is an important trust/safety interaction to compare with autonomous clients. [Gmail Help: collaborate with Gemini](https://support.google.com/mail/answer/14355636?co=GENIE.Platform%3DDesktop&hl=en)

### 5. Files and Google Workspace integration

- Users can insert Drive files as links or, where supported, conventional attachments. Gmail checks recipient access before sending and prompts the sender to adjust sharing, reducing broken-link mistakes. Organization administrators can constrain sharing. [Google Drive Help: send Drive attachments](https://support.google.com/drive/answer/2487407?hl=en)
- Gmail's side panel brings Calendar, Keep, Tasks, Contacts, and other Workspace apps alongside mail, supporting schedule checks, event edits, notes, and task capture without leaving the inbox. [Gmail Help: personalize your inbox](https://support.google.com/mail/answer/9259769?hl=en)
- Google treats Gmail as a Workspace surface rather than an isolated mailbox: Gemini can use Drive and Calendar context, and Gmail add-ons can place contextual workflows directly beside messages and compose windows. [Google for Developers: extend Gmail with Workspace add-ons](https://developers.google.com/workspace/add-ons/gmail)

### 6. Offline and continuity

- Gmail web can read, search, reply, and queue sends offline, but only in non-Incognito Chrome after offline mail is enabled. Offline sends remain in Outbox until connectivity returns; attachment preview is unavailable offline, synchronization depends on browser storage, and each account must be configured separately. This is both a capability and a clear opening for a native client with stronger offline support. [Gmail Help: Gmail offline](https://support.google.com/mail/answer/1306849?hl=en)
- Google documents add-ons as working in Gmail on both desktop and mobile, allowing an extension to preserve more workflow continuity than a desktop-only browser extension. Exact mobile UI and feature support still need feature-specific testing. [Google for Developers: extend Gmail with Workspace add-ons](https://developers.google.com/workspace/add-ons/gmail)

### 7. Multiple identities, delegation, and team workflows

- Gmail supports delegated inboxes: delegates can read, send, and delete mail, but cannot change the owner's password or use Chat. A personal Gmail account can add up to 10 delegates; Workspace accounts can add up to 1,000, with Google noting typical simultaneous access around 40. Messages sent by a delegate expose the delegate's address. [Gmail Help: delegate and collaborate](https://support.google.com/mail/answer/138350?hl=en)
- Delegation is narrower than full account access. Google explicitly excludes several integrated or sensitive features for delegates, including Drive attachments, Tasks, Chat/Meet, Gemini, client-side encryption, Smart Compose, Smart Reply, and some mobile behaviors. A client aimed at shared inboxes could differentiate here, but must model permissions and auditability carefully. [Gmail Help: delegate and collaborate](https://support.google.com/mail/answer/138350?hl=en)

### 8. Privacy and security-facing workflows

- **Confidential mode** can set an expiry, revoke access, disable recipient forwarding/copying/printing/downloading, and optionally require an SMS passcode in supported regions. Google cautions that it cannot stop screenshots, photographs, or malicious copying, so it is a deterrence/access-control feature rather than DRM. [Gmail Help: confidential email](https://support.google.com/mail/answer/7674059?co=GENIE.Platform%3DDesktop&hl=en)
- Workspace environments may add administrator-controlled capabilities and restrictions, including confidential mode availability, sharing controls, read receipts, client-side encryption, and API/add-on authorization. Comparisons should therefore test both personal Gmail and managed Workspace accounts rather than treating Gmail as one uniform product.
- For eligible, administrator-configured Workspace editions, **client-side encryption** encrypts message bodies, inline images, and attachments in the browser before Google storage. Subjects, timestamps, and recipient lists are not client-side encrypted. This is distinct from confidential mode and is relevant to regulated deployments. [Gmail Help: client-side encryption](https://support.google.com/mail/answer/13317990?hl=en)
- Gmail API permissions are granular but consequential: Google classifies broad mailbox read/modify/compose scopes as sensitive or restricted, while add-ons can use narrower current-message/current-action scopes. An integration's requested scopes, verification burden, and data handling are product differentiators in their own right. [Google for Developers: Gmail API scopes](https://developers.google.com/workspace/gmail/api/auth/scopes)

### 9. Extensibility and automation

- Google Workspace add-ons can show home pages, message-context cards, compose-context interfaces, connect to external services, take actions, and create drafts. They can be built with Apps Script or another runtime that returns the required card UI. [Google for Developers: Gmail add-ons](https://developers.google.com/workspace/add-ons/gmail)
- The Gmail developer platform also includes the REST API, Apps Script, IMAP/SMTP for alternative clients, AMP for interactive email, email markup, and promotions annotations. These make Gmail both a mail client and an integration platform. [Google for Developers: Gmail](https://developers.google.com/workspace/gmail)
- The Gmail API can expose messages, threads, drafts, labels, filters, and settings subject to authorization scopes. Product comparisons should separate what is impossible from what is possible but limited by OAuth verification, administrator policy, rate limits, or API/UI differences. [Google for Developers: Gmail API](https://developers.google.com/workspace/gmail/api/guides)
- Gmail API push synchronization uses Cloud Pub/Sub rather than a permanent mailbox stream. Watches must be renewed at least every seven days; notifications can be delayed or dropped, and Google documents a maximum notification rate of one event per second per watched user. Robust clients therefore need history-based incremental sync plus periodic reconciliation. [Google for Developers: push notifications](https://developers.google.com/workspace/gmail/api/guides/push)

### 10. Accessibility

- Gmail documents screen-reader workflows for NVDA, JAWS, ChromeVox, and VoiceOver, along with landmark navigation, spoken feedback, braille support, text scaling, reading-pane options, and extensive keyboard operation. A replacement UI should be tested as an accessibility surface, not assumed equivalent because the underlying mail is accessible. Some behavior varies by browser, operating system, locale, view, and assistive-technology configuration. [Gmail Help: screen readers](https://support.google.com/mail/answer/90559?hl=en) [Gmail Help: accessibility features](https://support.google.com/mail/answer/6115187?hl=en)

## Implications for a plugin/client gap analysis

Use the following as high-value evaluation questions:

- Does it preserve Gmail labels, categories, thread semantics, archive state, snooze, drafts, scheduled messages, and search behavior, or create a parallel state model that can drift?
- Can users perform the complete triage loop—scan, classify, search, bulk-act, snooze, follow up, and convert mail into tasks/events—without returning to Gmail?
- Does compose support Gmail identities, signatures, templates, formatting, Drive permissions, confidential mode, scheduled send, and safe draft synchronization?
- Is the product materially better for one hard workflow (for example shared inboxes, offline work, high-volume keyboard triage, CRM context, or explainable AI), rather than merely reproducing Gmail's surface UI?
- Which features depend on personal Gmail versus Workspace, paid Gemini plans, administrator enablement, supported languages, regions, Chrome, or desktop-only settings?
- What OAuth scopes are requested, what actions require confirmation, where is mail content processed, and how are delegated/shared actions attributed?
- Does functionality carry across Gmail web and mobile? A browser extension may be rich on desktop but absent on mobile, whereas a Workspace add-on can surface on both.
- Does it meet or exceed Gmail's keyboard and screen-reader workflows, including focus order, landmarks, announcements for asynchronous actions, and bulk-operation feedback?

## Caveats

- Gmail changes continuously. The linked Help pages are the source of truth for current rollout and eligibility, especially Gemini features.
- Google documentation sometimes describes a feature at several rollout levels (all users, personal US-only, eligible Workspace/Google AI plans, or experiments). Avoid unqualified claims of universal availability.
- This research establishes the Gmail baseline; it does not yet inspect or score the current UkrNetPlugin implementation.
