# Day 12: Mon 2027-01-04

## YouTube long video (about 12.4 min, 2224 words, pillar A)

**Title options:**

1. AI Workflow Automation Tutorial: Your First n8n Workflow
2. n8n for Beginners: Build Your First AI Workflow
3. Your First n8n Automation in 20 Minutes (No Code)

**Thumbnail:** n8n FIRST WORKFLOW (Left: three glowing nodes connected by cyan lines (Form > AI > Email). Right: big yellow n8n FIRST WORKFLOW on #0B0F19, Nexo pointing., accent yellow)

**Chapters:**

```
0:00 What you'll build today
0:52 What n8n is, in plain words
1:56 Before you start
2:50 Step 1: create the workflow
3:27 Step 2: the form trigger
4:23 Step 3: connect your AI
5:07 Step 4: write the AI prompt
6:01 Step 5: send it with Gmail
6:41 Test the whole workflow
7:23 Switch it on
8:00 Check it's working
8:35 Make it better in week two
9:17 Reuse the pattern everywhere
10:04 What it costs and saves
10:41 Your questions, then the recap
```

The hand-off beat to the next video is added automatically on the day, pointing only at a public video or playlist.

### Beat-by-beat script

#### What you'll build today

- **[0:00]** [VOICEOVER] Every new lead, summarised by AI and sitting in your inbox, without you lifting a finger.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] LEADS ON AUTOPILOT
- **[0:06]** [VOICEOVER] Here's the finished result. Someone fills in your form, and a minute later you get an email with a three-line summary, an urgency rating and a reply you can send. This is an example screen of what lands in your inbox.  
  [VISUAL: SCREEN DEMO (Gmail): output Subject: New lead: Maria (urgency: High); output Maria, bakery owner. Wants 200 cupcakes, about $400, by Friday.; output Draft reply: Hi Maria, thanks for reaching out! Friday works, I'll send a quote today.]  
  [ON-SCREEN TEXT] THE FINISHED EMAIL
- **[0:19]** [VOICEOVER] The workflow has just three steps. A form trigger catches the lead. An AI step summarises it, rates it and drafts a reply. And a Gmail step sends it to you. Once you understand these three, you can build almost anything in n8n.  
  [VISUAL: DIAGRAM: Form trigger > AI step > Gmail]  
  [ON-SCREEN TEXT] 3 STEPS
- **[0:34]** [VOICEOVER] This is a beginner tutorial, so we go click by click, and you don't need to write any code. The full checklist and the AI prompt are free in the description, so you can follow along with me. But what exactly is n8n, and why use it instead of a spreadsheet and a reminder?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] BEGINNER FRIENDLY

#### What n8n is, in plain words

- **[0:52]** [VOICEOVER] n8n is a workflow automation tool. You connect apps together with little blocks called nodes, so that when something happens in one app, something else happens automatically. Think of it as: when this happens, do that, with as many steps as you like.  
  [VISUAL: CALLOUT: In plain words: Blocks called nodes connect your apps: when this happens, do that, with as many steps as you like.]  
  [ON-SCREEN TEXT] WHAT IS n8n?
- **[1:06]** [VOICEOVER] There are two kinds of nodes you'll use today. A trigger starts the workflow, like a new form entry. Action nodes do things, like asking an AI or sending an email. Every workflow starts with exactly one trigger.  
  [VISUAL: TABLE: Node type | Example | Job / Trigger | Form submission | Starts it; Action | AI step | Thinks; Action | Gmail | Sends]  
  [ON-SCREEN TEXT] TRIGGERS AND ACTIONS
- **[1:19]** [VOICEOVER] You can use n8n in two ways. n8n Cloud runs it for you, with a free trial to start. Or you can host the free community version yourself, on your own computer or server. For a first workflow, the cloud is the easiest choice.  
  [VISUAL: CALLOUT: CLOUD OR SELF-HOSTED: You can use n8n in two ways. n8n Cloud runs it for you, with a free trial to start. Or you can host the free community version yourself, on your own computer or]  
  [ON-SCREEN TEXT] CLOUD OR SELF-HOSTED
- **[1:33]** [VOICEOVER] Here's what an n8n workflow looks like on screen: boxes joined by lines, each box one step. This is an example of the one we'll build, with the form on the left, the AI in the middle, and Gmail on the right.  
  [VISUAL: SCREEN DEMO (n8n): output (Form Trigger) ---> (AI step) ---> (Gmail); output 3 nodes, 2 connections]  
  [ON-SCREEN TEXT] WHAT IT LOOKS LIKE
- **[1:47]** [VOICEOVER] If you've used Zapier or Make, this will feel familiar. If you haven't, even better, no bad habits. So what do you need before you click anything?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] NO BAD HABITS

#### Before you start

- **[1:56]** [VOICEOVER] You need four things. An n8n account, either a cloud trial or a self-hosted copy. A Gmail account for sending the email. An API key for the AI you want to use, such as OpenAI or Google Gemini. And about twenty minutes.  
  [VISUAL: TABLE: Item | Notes / n8n | Cloud trial or self-hosted; Gmail | To send the summary; AI API key | OpenAI or Gemini; Time | About 20 minutes]  
  [ON-SCREEN TEXT] WHAT YOU NEED
- **[2:10]** [VOICEOVER] A quick word on the AI key. It's a bit like a password that lets n8n use the AI on your behalf, and AI providers usually charge per use. A few lead summaries cost very little, but check the provider's pricing page and set a spending limit.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] ABOUT API KEYS
- **[2:26]** [VOICEOVER] If you'd rather not set up an AI key at all, check what's built in. n8n Cloud has offered some AI features and credits on its plans, and those offers change, so look at n8n's own pricing page before you decide.  
  [VISUAL: CALLOUT: Plans change: Check n8n's pricing page for any built-in AI options before creating your own key.]  
  [ON-SCREEN TEXT] CHECK WHAT'S BUILT IN
- **[2:40]** [VOICEOVER] Never paste your API key into a chat, a comment or a screenshot. It goes into n8n's credentials, and nowhere else. Got all four? Then where do you actually start?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] KEYS STAY SECRET

#### Step 1: create the workflow

- **[2:50]** [VOICEOVER] Log in to n8n and create a new workflow. You'll see an empty canvas with a button to add your first step. Give the workflow a clear name at the top, like New lead summary, so you can find it later.  
  [VISUAL: SCREEN DEMO (n8n): click; type Name: New lead summary; output Empty canvas: Add first step]  
  [ON-SCREEN TEXT] 1: NEW WORKFLOW
- **[3:04]** [VOICEOVER] Here's how to read the canvas. Steps appear as boxes, and the lines between them show the order data flows in. Data moves from left to right, from the trigger at the start to the last action at the end.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] READING THE CANVAS
- **[3:17]** [VOICEOVER] Simple rule for beginners: build one step, test it, then add the next. Never build all three and hope. So the canvas is ready. But how does a lead get in?  
  [VISUAL: CALLOUT: ONE STEP AT A TIME: Simple rule for beginners: build one step, test it, then add the next. Never build all three and hope. So the canvas is ready. But how does a lead get in?]  
  [ON-SCREEN TEXT] ONE STEP AT A TIME

#### Step 2: the form trigger

- **[3:27]** [VOICEOVER] Click to add the first step and search for form. Choose the n8n Form Trigger, the one that starts the workflow on form submission. This gives you a real web form, hosted by n8n, with no extra tools needed.  
  [VISUAL: SCREEN DEMO (n8n): click; type Search: form; click]  
  [ON-SCREEN TEXT] 2: FORM TRIGGER
- **[3:41]** [VOICEOVER] Now add your form fields. Keep it short, five fields is plenty: name, email, what do you need, budget, and deadline. Give the form a friendly title, like Get a quote, because that's what your customers will see.  
  [VISUAL: CALLOUT: ADD THE FIELDS: Now add your form fields. Keep it short, five fields is plenty: name, email, what do you need, budget, and deadline. Give the form a friendly title, like Get a ]  
  [ON-SCREEN TEXT] ADD THE FIELDS
- **[3:53]** [VOICEOVER] Notice there are two links. The test link is for you, while you build. The production link is the one you share with customers, and it only works once the workflow is switched on. Mixing them up is the most common beginner mistake.  
  [VISUAL: TABLE: Link | Use it for / Test URL | Building and testing; Production URL | Real customers, once it's on]  
  [ON-SCREEN TEXT] TWO LINKS
- **[4:08]** [VOICEOVER] Click to test the step and fill in the form yourself with a fake lead. You'll see the answers appear in n8n as data. That data is what every next step will use. Now the lead is in. But how does the AI read it?  
  [VISUAL: CALLOUT: Your first data: Submit a fake lead with the test link. The answers appear in n8n as data for the next steps.]  
  [ON-SCREEN TEXT] TEST THE FORM

#### Step 3: connect your AI

- **[4:23]** [VOICEOVER] Add the next step and search for the AI you want. n8n has nodes for well-known AI providers, and an AI Agent node too. For this workflow, a simple chat or message node from your provider is enough. The exact names can change, so pick the closest match.  
  [VISUAL: SCREEN DEMO (n8n): click; type Search: OpenAI (or Gemini); click]  
  [ON-SCREEN TEXT] 3: ADD AN AI STEP
- **[4:39]** [VOICEOVER] The first time, n8n asks for credentials. Create a new credential, paste your API key there, and save it. It's stored in n8n, so you only do this once, and every future workflow can reuse it.  
  [VISUAL: CALLOUT: ADD CREDENTIALS: The first time, n8n asks for credentials. Create a new credential, paste your API key there, and save it. It's stored in n8n, so you only do this once, and ever]  
  [ON-SCREEN TEXT] ADD CREDENTIALS
- **[4:51]** [VOICEOVER] If the connection fails, it's nearly always the key: a missing character, an old key, or no billing set up with the provider. Create a fresh key and try again before you change anything else. The AI is connected. But what do you tell it, so it doesn't just guess?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] IF IT FAILS

#### Step 4: write the AI prompt

- **[5:07]** [VOICEOVER] Now paste the AI prompt from the description into the message box. Then drag the form fields into it from the left panel, so the AI sees the real answers. In n8n, those fields appear as expressions in double curly brackets.  
  [VISUAL: SCREEN DEMO (n8n): type Summarise this new lead in 3 lines: who, what they need, budget and deadline.; type Rate urgency High / Medium / Low with one reason. Draft a 2-sentence reply.; type Lead: {{ $json('Name') }} / {{ $json('What do you need?') }} / {{ $json('Budget') }}]  
  [ON-SCREEN TEXT] 4: THE PROMPT
- **[5:21]** [VOICEOVER] Here's why each line of the prompt matters. The three-line summary saves you reading. The urgency rating tells you who to answer first. The draft reply saves typing. And use only the form data stops the AI inventing details about your lead.  
  [VISUAL: TABLE: Prompt line | Saves you / 3-line summary | Reading time; Urgency rating | Deciding who's first; 2-sentence reply | Typing; Only the form data | Invented details]  
  [ON-SCREEN TEXT] WHY EACH LINE
- **[5:35]** [VOICEOVER] Test the step. Using your fake lead, you should see a short summary, an urgency rating with a reason, and a draft reply. If it's too long, add a word limit. If it rates everything high, add what high means for your business.  
  [VISUAL: SCREEN DEMO (n8n): click; output Maria, bakery owner. 200 cupcakes, about $400, Friday. Urgency: High (3 days away).]  
  [ON-SCREEN TEXT] TEST THE AI STEP
- **[5:49]** [VOICEOVER] Tip: write what high urgency means, like deadline within a week or budget over five hundred dollars. The AI follows your definition. You've got a summary and a draft. But how does it reach your inbox?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] DEFINE URGENT

#### Step 5: send it with Gmail

- **[6:01]** [VOICEOVER] Add the last step: search for Gmail and choose send a message. Connect your Gmail account when it asks, using Google's sign-in. Then set the recipient to your own email address.  
  [VISUAL: SCREEN DEMO (n8n): click; click; click; type To: you@yourbusiness.com]  
  [ON-SCREEN TEXT] 5: GMAIL
- **[6:12]** [VOICEOVER] Now build the email. In the subject, put New lead, then drag in the name field and the urgency. In the body, drag in the AI's answer. Now every email tells you at a glance who it is and how urgent it is.  
  [VISUAL: CALLOUT: BUILD THE EMAIL: Now build the email. In the subject, put New lead, then drag in the name field and the urgency. In the body, drag in the AI's answer. Now every email tells you ]  
  [ON-SCREEN TEXT] BUILD THE EMAIL
- **[6:26]** [VOICEOVER] Only connect the Gmail account you need, and only give it permission to send. If you ever stop using this workflow, remove the connection too. Access you don't use is just risk. Every block works on its own. But do they work together?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] MINIMAL ACCESS

#### Test the whole workflow

- **[6:41]** [VOICEOVER] Now test everything end to end. Run the workflow, open the test form link, and submit another fake lead. Watch each box turn green as the data flows through, and then check your inbox.  
  [VISUAL: SCREEN DEMO (n8n): click; output Form Trigger: 1 item; output AI step: done; output Gmail: message sent]  
  [ON-SCREEN TEXT] TEST END TO END
- **[6:52]** [VOICEOVER] Here's the email that arrives. A clear subject with the name and urgency, the three-line summary, and the draft reply. If anything looks wrong, you'll know exactly which box to fix, because n8n shows each step's input and output.  
  [VISUAL: CALLOUT: CHECK YOUR INBOX: Here's the email that arrives. A clear subject with the name and urgency, the three-line summary, and the draft reply. If anything looks wrong, you'll know exac]  
  [ON-SCREEN TEXT] CHECK YOUR INBOX
- **[7:05]** [VOICEOVER] Try three fake leads before going live: a perfect one, a vague one, and a rude one. The vague one should get a medium or low rating, and the reply should ask a question. The rude one should still get a polite draft. Tests pass. So how do you make it run without you?  
  [VISUAL: TABLE: Test lead | Good result / Perfect | Clear summary, right rating; Vague | Lower rating, asks a question; Rude | Still a polite draft]  
  [ON-SCREEN TEXT] 3 TEST LEADS

#### Switch it on

- **[7:23]** [VOICEOVER] When the tests pass, switch the workflow on so it runs by itself. In n8n that's the control at the top of the editor that makes the workflow active. Then copy the production form link, not the test one.  
  [VISUAL: SCREEN DEMO (n8n): click; click; click]  
  [ON-SCREEN TEXT] SWITCH IT ON
- **[7:36]** [VOICEOVER] Put that link everywhere customers reach you. Your website contact page, your Instagram bio, your email signature, even a QR code at the counter. Every place it goes is another lead that arrives already summarised.  
  [VISUAL: TABLE: Place | Example / Website | Get a quote button; Instagram bio | Link in bio; Email signature | Need a quote? link; Shop counter | QR code]  
  [ON-SCREEN TEXT] SHARE THE LINK
- **[7:48]** [VOICEOVER] And that's it. Your first automation is live. It works while you sleep, on weekends and on holidays, and it never forgets to check the form. But how do you know it's still working next Tuesday?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] IT'S LIVE

#### Check it's working

- **[8:00]** [VOICEOVER] For the first week, check the executions list every day. n8n keeps a list of every time the workflow ran, and whether it succeeded or failed. It's the fastest way to spot a problem before a customer notices.  
  [VISUAL: CALLOUT: Your safety net: n8n lists every run and whether it worked. Check it daily in week one.]  
  [ON-SCREEN TEXT] CHECK EXECUTIONS
- **[8:13]** [VOICEOVER] Here are the most common failures and their fixes. AI step failed: check your API key or credit. Gmail failed: reconnect your Google sign-in. No runs at all: you shared the test link instead of the production link.  
  [VISUAL: TABLE: Problem | Fix / AI step failed | Check API key or credit; Gmail failed | Reconnect Google sign-in; No runs at all | Share the production link; Odd summaries | Tighten the prompt]  
  [ON-SCREEN TEXT] COMMON FAILURES
- **[8:25]** [VOICEOVER] Here's the mistake I see most: sharing the test link. It only works while you're testing. Always share the production one. It's working. So what's the first upgrade worth making?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] SHARE PRODUCTION LINK

#### Make it better in week two

- **[8:35]** [VOICEOVER] Once the basics work, here are three easy upgrades. Add a Google Sheets step to log every lead in a spreadsheet. Add a condition so only high-urgency leads also send you a text. And add a reply email to the customer saying you got their request.  
  [VISUAL: TABLE: Upgrade | Node to add / Log every lead | Google Sheets: append row; Alert for urgent ones | If node + a message app; Thank the customer | Gmail: send to lead]  
  [ON-SCREEN TEXT] 3 EASY UPGRADES
- **[8:51]** [VOICEOVER] Here's what the upgraded workflow looks like. The form still starts it, the AI still summarises, but now there's a branch: urgent leads get an extra alert, and every lead gets logged and thanked.  
  [VISUAL: DIAGRAM: Form > AI step > Is it urgent? > Alert + log > Thank-you email]  
  [ON-SCREEN TEXT] THE UPGRADED FLOW
- **[9:02]** [VOICEOVER] Add one upgrade at a time, test it, and only then add the next. That way, when something breaks, you know exactly what changed. It's the same rule as step one: one block, one test. But is this pattern only good for leads? Not at all.  
  [VISUAL: CALLOUT: Same rule: Add one upgrade, test it, then the next. You always know what changed.]  
  [ON-SCREEN TEXT] ONE UPGRADE AT A TIME

#### Reuse the pattern everywhere

- **[9:17]** [VOICEOVER] Here's the real lesson of today. You didn't just build a lead workflow. You learned a pattern: something arrives, AI reads it and decides, and the result goes where you'll see it. That same pattern solves dozens of everyday admin jobs.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] THE PATTERN
- **[9:31]** [VOICEOVER] Here are four workflows you can build with exactly the same three blocks, just a different trigger and prompt. Support emails sorted by topic. Reviews summarised every week. Invoices checked for missing details. Job applications given a short summary.  
  [VISUAL: TABLE: Trigger | AI does | Delivered to / New support email | Sorts by topic | Your inbox; New review | Weekly summary | Email; New invoice | Checks for gaps | Sheet; New application | Short summary | Email]  
  [ON-SCREEN TEXT] SAME BLOCKS, NEW JOBS
- **[9:44]** [VOICEOVER] For job applications especially, keep a human in charge of every decision. Let the AI summarise, never let it reject anyone. Summaries save time, decisions stay with you.  
  [VISUAL: CALLOUT: Summaries, not decisions: AI can summarise applications. Decisions about people always stay with a human.]  
  [ON-SCREEN TEXT] HUMANS DECIDE
- **[9:54]** [VOICEOVER] Pick one of these for next week. Same three blocks, twenty minutes, and another hour back every week. So what does all this cost, and what does it really save?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] PICK ONE FOR NEXT WEEK

#### What it costs and saves

- **[10:04]** [VOICEOVER] Let's talk honestly about cost and time, with an example. n8n has its own plans, and the AI provider charges per use, so check both pricing pages. On the time side, if reading and rating each lead takes five minutes, and you get ten a day, that's fifty minutes saved daily.  
  [VISUAL: TABLE:  | Example / Leads a day | 10; By hand | 5 min each; With the workflow | Under 1 min each; Time back | About 40-50 min a day]  
  [ON-SCREEN TEXT] COST vs TIME
- **[10:21]** [VOICEOVER] Your numbers will differ, so measure your own. Time yourself handling five leads by hand this week, then five with the workflow. That's the real number to compare with the cost.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] MEASURE YOURS
- **[10:31]** [VOICEOVER] And the hidden win: urgent leads get answered first. That alone can win you jobs you'd have missed. Still got questions? Here are the ones people ask most.  
  [VISUAL: CALLOUT: FASTER = MORE JOBS: And the hidden win: urgent leads get answered first. That alone can win you jobs you'd have missed. Still got questions? Here are the ones people ask most.]  
  [ON-SCREEN TEXT] FASTER = MORE JOBS

#### Your questions, then the recap

- **[10:41]** [VOICEOVER] Quick questions about n8n. First: do I need to be a programmer? No. Everything in this video uses the visual editor. You drag nodes, connect them, and fill in fields. Code is optional, for later.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] DO I NEED TO CODE?
- **[10:52]** [VOICEOVER] Second: cloud or self-hosted? Beginners should start with n8n's cloud version. Self-hosting is powerful and can save money later, but you have to look after updates and security yourself.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] START WITH CLOUD
- **[11:02]** [VOICEOVER] Third: what if a workflow fails? n8n keeps a list of executions, so you can open a failed run and see exactly which node broke and why. Usually it's a changed field name or an expired login.  
  [VISUAL: CALLOUT: Check the executions: Open the failed run, find the node that broke, and fix the field or the login.]  
  [ON-SCREEN TEXT] WHEN IT FAILS
- **[11:15]** [VOICEOVER] Fourth: what should I build next? Pick one boring task you do every week, like copying form answers into a sheet, and automate just that. Small wins teach you faster than big projects.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] NEXT: ONE BORING TASK
- **[11:26]** [VOICEOVER] And a final tip: name every node clearly, like Get new form answers or Summarise with AI. In three months, you'll open this workflow again, and clear names make it obvious what each step does. Clear names also help a colleague take over the workflow if you're away, without needing you to explain anything, and they make error messages much easier to understand.  
  [VISUAL: CALLOUT: Future you says thanks: Clear node names make old workflows easy to understand and fix.]  
  [ON-SCREEN TEXT] NAME YOUR NODES
- **[11:47]** [VOICEOVER] Let's recap. Create a workflow. Add the form trigger. Connect your AI with credentials. Paste the prompt and drag in the fields. Add Gmail. Test with three fake leads. Switch it on, and share the production link.  
  [VISUAL: DIAGRAM: Form > AI > Prompt > Gmail > Test > Go live]  
  [ON-SCREEN TEXT] THE RECAP
- **[11:59]** [VOICEOVER] The full checklist and the AI prompt are free in the description and the pinned comment. If you decide to sign up for n8n through the link there, it may be an affiliate link, and the description will say so.  
  [VISUAL: CALLOUT: Free checklist: Every click from this video, plus the AI prompt. In the description and pinned comment.]  
  [ON-SCREEN TEXT] CHECKLIST IN DESCRIPTION
- **[12:12]** [VOICEOVER] Build it this weekend. Once one workflow runs on its own, you'll start seeing automations everywhere. And on Wednesday, I compare n8n with Zapier and Make, so you know which one fits your business best.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] BUILD IT THIS WEEKEND

### SEO description

```
An AI workflow automation tutorial for beginners, built step by step in n8n with no code. A beginner n8n tutorial: build your first AI workflow with no code. A form catches each new lead, an AI step summarises it, rates urgency and drafts a reply, and Gmail sends it to your inbox. Free checklist and prompt below.

FREE: n8n first workflow checklist + AI prompt (copy it, replace the parts in brackets)
n8n FIRST WORKFLOW CHECKLIST: form lead > AI summary > email
1) Sign up for n8n Cloud (free trial) or run the free self-hosted version.
2) New workflow > add trigger: n8n Form Trigger ("On form submission"). Fields: Name, Email, What do you need?, Budget, Deadline.
3) Add an AI step (an AI Agent or OpenAI / Gemini node). Connect your AI credentials.
4) Paste the AI prompt below.
5) Add a Gmail node: Send a message to yourself. Subject: New lead: {{name}}. Body: the AI summary.
6) Test with a fake lead. Check the email.
7) Switch the workflow on (make it active) and share the form link.
8) Check Executions after day one.

AI PROMPT: Summarise this new lead in 3 lines: who they are, what they need, budget and deadline. Then rate urgency High / Medium / Low with one reason. Then draft a 2-sentence friendly reply I can send. Use only the form data. Lead: {{form data}}

Chapters:
0:00 What you'll build today
0:52 What n8n is, in plain words
1:56 Before you start
2:50 Step 1: create the workflow
3:27 Step 2: the form trigger
4:23 Step 3: connect your AI
5:07 Step 4: write the AI prompt
6:01 Step 5: send it with Gmail
6:41 Test the whole workflow
7:23 Switch it on
8:00 Check it's working
8:35 Make it better in week two
9:17 Reuse the pattern everywhere
10:04 What it costs and saves
10:41 Your questions, then the recap

New AI and automation videos every week: https://www.youtube.com/@AInAutomate?sub_confirmation=1

Made with AI: the script, the voice and Nexo the 3D robot host are AI-generated. Tool features change often, so check the tool's own site before you rely on a tip. On-screen app screens are illustrated examples, not recordings.

#AI #AItools #automation
```

### Pinned comment

```
FREE n8n first workflow checklist + AI prompt:
n8n FIRST WORKFLOW CHECKLIST: form lead > AI summary > email
1) Sign up for n8n Cloud (free trial) or run the free self-hosted version.
2) New workflow > add trigger: n8n Form Trigger ("On form submission"). Fields: Name, Email, What do you need?, Budget, Deadline.
3) Add an AI step (an AI Agent or OpenAI / Gemini node). Connect your AI credentials.
4) Paste the AI prompt below.
5) Add a Gmail node: Send a message to yourself. Subject: New lead: {{name}}. Body: the AI summary.
6) Test with a fake lead. Check the email.
7) Switch the workflow on (make it active) and share the form link.
8) Check Executions after day one.

AI PROMPT: Summarise this new lead in 3 lines: who they are, what they need, budget and deadline. Then rate urgency High / Medium / Low with one reason. Then draft a 2-sentence friendly reply I can send. Use only the form data. Lead: {{form data}}

What's the next thing you'd automate after leads? Best idea gets its own video.
```

## Trailer: 9:16 vertical video (Short + Reel + FB Reel) (about 39 s, 113 words)

**Title:** Every new lead, summarised and emailed to you  
**Comment keyword:** FLOW  
**Featured tool:** n8n

**Related video (set in Studio):** This long video (the trailer's Related video)

| Time | [VOICEOVER] | [VISUAL/CAMERA] | [ON-SCREEN TEXT] | [SFX] |
|---|---|---|---|---|
| 0-4s | New lead in. Ten seconds later, you know if it's worth calling. How? | nexo_closeup, zoom 1.0x to 1.12x | WORTH A CALL? | bass |
| 4-9s | Three free steps in n8n, and you don't write a line of code. | nexo_wide, zoom 1.12x to 1.0x | 3 STEPS, NO CODE | whoosh |
| 9-12s | Step one: a form trigger catches each new lead instantly. | numbered_point, zoom 1.0x to 1.12x | 1: FORM CATCHES LEAD | pop |
| 12-17s | But how does an automation tell a hot lead from a time-waster? | nexo_closeup, zoom 1.12x to 1.0x | HOT OR NOT? | whoosh |
| 17-21s | Step two: an AI step rates urgency, using only what the form says. | screen_mockup: types "Summarise this lead in 3 lines, rate urgency, draft a 2-sentence reply. Use only the form data.", reply "Maria, bakery owner. Wants 200 cupcakes, $400, by Friday. Urgency: High (3 days).", zoom 1.0x to 1.12x | 2: AI SUMMARY | click |
| 21-25s | Step three: Gmail sends you three lines and a draft reply. | numbered_point, zoom 1.12x to 1.0x | 3: EMAIL TO YOU | pop |
| 25-28s | You stop digging through forms. The summary comes to you. | side_by_side: BEFORE "Check form, read, rate, reply" vs AFTER "Read 3 lines, send the draft", zoom 1.0x to 1.12x | BEFORE vs AFTER | whoosh |
| 28-32s | Test it with a fake lead first, then switch it on. | text_overlay, zoom 1.12x to 1.0x | TEST, THEN SWITCH ON | whoosh |
| 32-36s | Every lead, rated in ten seconds. Full build on our channel. | nexo_wide, zoom 1.0x to 1.12x | FULL BUILD ON CHANNEL | ding |
| 36-39s | Steps are in the description. Comment FLOW for more. | comment_keyword_card, zoom 1.12x to 1.0x | COMMENT "FLOW" | ding |

**Copy-paste asset (n8n first workflow checklist):**

```
1) n8n Form Trigger: Name, Email, Need, Budget, Deadline
2) AI step: "Summarise this lead in 3 lines, rate urgency High/Medium/Low with one reason, draft a 2-sentence reply. Use only the form data."
3) Gmail: send to me, subject New lead: (name)
4) Test with a fake lead
5) Switch it on, share the form link
6) Check Executions after day one
```

**YouTube description:**

```
Build a no-code n8n workflow that summarises every new form lead with AI and emails it to you. Checklist below; the full click-by-click build is on our channel.

Steps: n8n first workflow checklist
1) n8n Form Trigger: Name, Email, Need, Budget, Deadline
2) AI step: "Summarise this lead in 3 lines, rate urgency High/Medium/Low with one reason, draft a 2-sentence reply. Use only the form data."
3) Gmail: send to me, subject New lead: (name)
4) Test with a fake lead
5) Switch it on, share the form link
6) Check Executions after day one

What would you automate after leads?

New AI and automation tips every day: https://www.youtube.com/@AInAutomate?sub_confirmation=1
Reels on Facebook: https://www.facebook.com/AInAutomate

Made with AI: the script, the voice and Nexo the 3D robot host are AI-generated. Tool features change often, so check the tool's own site before you rely on a tip.

#AI #AItools #automation #shorts
```

**YouTube pinned comment (pin it in Studio once the Short is public):**

```
n8n first workflow checklist:
1) n8n Form Trigger: Name, Email, Need, Budget, Deadline
2) AI step: "Summarise this lead in 3 lines, rate urgency High/Medium/Low with one reason, draft a 2-sentence reply. Use only the form data."
3) Gmail: send to me, subject New lead: (name)
4) Test with a fake lead
5) Switch it on, share the form link
6) Check Executions after day one

What would you automate after leads?
```

**Instagram caption** (keep the first line only once the ManyChat automation for this keyword is live):

```
New lead in. Ten seconds later, you know if it's worth calling. How?

Comment FLOW and I'll DM you the n8n first workflow checklist. Or copy it right here:

1) n8n Form Trigger: Name, Email, Need, Budget, Deadline
2) AI step: "Summarise this lead in 3 lines, rate urgency High/Medium/Low with one reason, draft a 2-sentence reply. Use only the form data."
3) Gmail: send to me, subject New lead: (name)
4) Test with a fake lead
5) Switch it on, share the form link
6) Check Executions after day one

What would you automate after leads?

Made with AI: script, voice and Nexo the robot host are AI-generated.
#AI #AItools #automation #productivity
```

**ManyChat (Instagram, keyword FLOW): public reply to the comment:**

```
Sent! Check your DMs for the n8n first workflow checklist.
```

**ManyChat DM:**

```
Here's the n8n first workflow checklist from the video:

1) n8n Form Trigger: Name, Email, Need, Budget, Deadline
2) AI step: "Summarise this lead in 3 lines, rate urgency High/Medium/Low with one reason, draft a 2-sentence reply. Use only the form data."
3) Gmail: send to me, subject New lead: (name)
4) Test with a fake lead
5) Switch it on, share the form link
6) Check Executions after day one

Replace the (brackets) with your details. Full walkthroughs: https://www.youtube.com/@AInAutomate
```

**Facebook Reel caption:**

```
Small business owners: let an automation read, rate and summarise every new lead for you.

Grab the n8n first workflow checklist in the first comment.

What would you automate after leads?

Made with AI: script, voice and Nexo the robot host are AI-generated.
```

**Facebook first comment:**

```
n8n first workflow checklist:

1) n8n Form Trigger: Name, Email, Need, Budget, Deadline
2) AI step: "Summarise this lead in 3 lines, rate urgency High/Medium/Low with one reason, draft a 2-sentence reply. Use only the form data."
3) Gmail: send to me, subject New lead: (name)
4) Test with a fake lead
5) Switch it on, share the form link
6) Check Executions after day one

More like this: https://www.youtube.com/@AInAutomate
```

