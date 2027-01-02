# Day 16: Fri 2027-01-08

## YouTube long video (about 12.4 min, 2212 words, pillar C)

**Title options:**

1. Automate Invoice Reminders and Get Paid Faster
2. Stop Chasing Late Payments (Make Automation)
3. Get Paid On Time Without the Awkward Emails

**Thumbnail:** GET PAID FASTER (Left: an invoice with a red OVERDUE stamp turning into a green PAID stamp. Right: big yellow GET PAID FASTER on #0B0F19, Nexo holding a coin., accent yellow)

**Chapters:**

```
0:00 The money you're leaving waiting
0:49 The three reminder stages
1:37 Step 1: the invoice sheet
2:28 Step 2: create the Make scenario
3:27 Step 3: the router and filters
4:10 Step 4: the emails
5:00 Step 5: update the sheet
5:34 Step 6: test it safely
6:18 Step 7: schedule it
6:56 Make paying effortless
7:42 Common errors and quick fixes
8:27 Bonus: a weekly cash summary
9:12 Keep the human touch
9:49 The time and money maths
10:28 Your questions, then the recap
```

The hand-off beat to the next video is added automatically on the day, pointing only at a public video or playlist.

### Beat-by-beat script

#### The money you're leaving waiting

- **[0:00]** [VOICEOVER] Late invoices, chased automatically and politely, while you get on with the real work.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] INVOICES ON AUTOPILOT
- **[0:05]** [VOICEOVER] Here's the problem. Most late payments aren't bad clients, they're busy ones. The invoice got buried. A polite reminder at the right time usually fixes it. But sending those reminders yourself is awkward, so it gets delayed, and the money stays out longer.  
  [VISUAL: CALLOUT: Busy, not bad: Most late payers are busy, not bad. A polite reminder at the right time usually works.]  
  [ON-SCREEN TEXT] THE REAL PROBLEM
- **[0:19]** [VOICEOVER] Here's what we'll build. Every morning, an automation checks a simple sheet of invoices. Anything overdue gets the right polite email for how late it is, and the sheet is updated so nobody gets the same reminder twice. This is an example of the sheet.  
  [VISUAL: SCREEN DEMO (Google Sheets): output 104 | Ana | $850 | Due Jan 2 | Paid? No | Last reminder: 3; output 105 | Tom | $400 | Due Jan 10 | Paid? Yes | -; output 106 | Lee | $1,200 | Due Dec 20 | Paid? No | Last reminder: 10]  
  [ON-SCREEN TEXT] WHAT WE'LL BUILD
- **[0:34]** [VOICEOVER] Three parts. A Google Sheet that lists your invoices. A Make scenario that runs every morning. And Gmail, which sends the right reminder. Plus three ready-made email templates, free in the description. But before you build anything, when should each reminder go out?  
  [VISUAL: DIAGRAM: Google Sheet > Make scenario > Gmail > 3 templates]  
  [ON-SCREEN TEXT] 3 PARTS

#### The three reminder stages

- **[0:49]** [VOICEOVER] First, the reminder plan, because the automation just follows it. Day three after the due date: a friendly nudge with the payment link. Day ten: a firmer follow-up asking when to expect payment. Day twenty-one: a polite final reminder asking for a date.  
  [VISUAL: TABLE: When | Tone | Ask / Day 3 | Friendly | Here's the link; Day 10 | Firmer | When can we expect it?; Day 21 | Final, still polite | Please reply with a date]  
  [ON-SCREEN TEXT] THE 3 STAGES
- **[1:03]** [VOICEOVER] Notice what's not in there: threats, late fees or angry words. The automation should never escalate beyond polite. Anything beyond day twenty-one is a personal conversation, from you, not a robot.  
  [VISUAL: CALLOUT: Robots stay polite: No threats, fees or anger in automated emails. After day 21, it's a personal conversation.]  
  [ON-SCREEN TEXT] NEVER ESCALATE
- **[1:13]** [VOICEOVER] Here's the mistake people make: one generic reminder sent every week. It gets ignored. Stages work because each one feels personal and timely.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] STAGES BEAT SPAM
- **[1:21]** [VOICEOVER] You can change the days to suit your business. Some use day one, seven and fourteen. The important part is having a plan, writing it down, and letting the system follow it every single time. So the plan is clear. Where does the automation read it from?  
  [VISUAL: CALLOUT: Adjust to fit: Day 1, 7 and 14 works too. What matters is a written plan the system follows every time.]  
  [ON-SCREEN TEXT] YOUR OWN DAYS

#### Step 1: the invoice sheet

- **[1:37]** [VOICEOVER] Create a Google Sheet called Invoices. Add these columns in the first row: invoice number, client, email, amount, due date, paid, and last reminder. Keep the names exactly like this, because Make will look for them.  
  [VISUAL: SCREEN DEMO (Google Sheets): type Invoice no | Client | Email | Amount | Due date | Paid? | Last reminder; type 104 | Ana Studio | ana@example.com | 850 | 2027-01-02 | No | 0]  
  [ON-SCREEN TEXT] 1: THE SHEET
- **[1:49]** [VOICEOVER] Here's what each column does. The due date is what the automation counts from. Paid tells it to stop. And last reminder remembers which stage was sent, so the same email never goes out twice.  
  [VISUAL: TABLE: Column | Job / Due date | Counting starts here; Paid? | Yes stops all reminders; Last reminder | 0, 3, 10 or 21: no repeats; Email | Where reminders go]  
  [ON-SCREEN TEXT] WHY EACH COLUMN
- **[2:01]** [VOICEOVER] Use a proper date format in the due date column, and set the paid column to a simple yes or no. Clean data is the difference between an automation that works and one that sends the wrong email.  
  [VISUAL: CALLOUT: Dates and yes/no: Use real dates and a plain Yes/No in Paid?. Messy cells cause wrong emails.]  
  [ON-SCREEN TEXT] CLEAN DATA
- **[2:13]** [VOICEOVER] Your one daily job from now on: when someone pays, change no to yes. That's it. Some invoicing tools can even update that for you, but a quick manual tick works perfectly well. The sheet is ready. But how does Make know who's late?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] YOUR ONLY JOB: YES

#### Step 2: create the Make scenario

- **[2:28]** [VOICEOVER] Now log in to Make and create a new scenario. Add your first module: Google Sheets, then search rows. Connect your Google account, choose the Invoices sheet, and add a filter so it only finds rows where paid is no.  
  [VISUAL: SCREEN DEMO (Make): click; click; type Filter: Paid? equals No; output 3 rows found]  
  [ON-SCREEN TEXT] 2: SEARCH UNPAID
- **[2:42]** [VOICEOVER] If you join Make through the link in the description, that's an affiliate link, so I may earn a small commission at no extra cost to you. The free plan is a good place to try this, check Make's pricing page for its current limits.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] ABOUT THE LINK
- **[2:57]** [VOICEOVER] Next, add a step that works out how many days late each invoice is. In Make you can do this with a set variable tool and a date formula: today minus the due date, in days. Here's an example result.  
  [VISUAL: SCREEN DEMO (Make): click; type days_overdue = dateDifference(now; Due date; days); output Ana: 8 days | Lee: 24 days]  
  [ON-SCREEN TEXT] COUNT DAYS LATE
- **[3:10]** [VOICEOVER] The exact formula name can differ slightly, and Make's help pages show the date functions. If it's fiddly, there's an easier trick: add a days-overdue column in the sheet with a simple formula, and let Make just read it. Make can see who's late. But how does it pick the right email?  
  [VISUAL: CALLOUT: Let the sheet count: Add a days-overdue column in the sheet with =TODAY()-E2, and Make just reads it.]  
  [ON-SCREEN TEXT] EASIER TRICK

#### Step 3: the router and filters

- **[3:27]** [VOICEOVER] Now add a router. It splits the flow into three routes, one for each reminder stage. On each route, add a filter that checks two things: how many days late, and which reminder was last sent.  
  [VISUAL: SCREEN DEMO (Make): click; output Route 1: friendly / Route 2: firmer / Route 3: final]  
  [ON-SCREEN TEXT] 3: THE ROUTER
- **[3:39]** [VOICEOVER] Here are the three filters. Route one: three to nine days late, and last reminder less than three. Route two: ten to twenty days, and last reminder less than ten. Route three: twenty-one days or more, and last reminder less than twenty-one.  
  [VISUAL: TABLE: Route | Days late | Last reminder / 1: Friendly | 3 to 9 | less than 3; 2: Firmer | 10 to 20 | less than 10; 3: Final | 21 or more | less than 21]  
  [ON-SCREEN TEXT] THE 3 FILTERS
- **[3:53]** [VOICEOVER] The last reminder check is the clever bit. It means each stage is sent exactly once. Even if the scenario runs every day for a month, Ana gets one friendly email, one firmer one, and one final one. Never ten. Routes are set. So what do the emails actually say?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] EXACTLY ONCE

#### Step 4: the emails

- **[4:10]** [VOICEOVER] At the end of each route, add a Gmail module that sends an email. Map the client's email address from the sheet, and paste the matching template from the description into the subject and body, with the invoice fields dragged in.  
  [VISUAL: SCREEN DEMO (Make): click; type To: {{Email}}; type Subject: Friendly reminder: invoice {{Invoice no}}; type Body: Hi {{Client}}, a friendly reminder that invoice {{Invoice no}} for {{Amount}}...]  
  [ON-SCREEN TEXT] 4: SEND THE EMAIL
- **[4:24]** [VOICEOVER] Here's the friendly day-three email as the client sees it. Short, warm, the amount, the date and the payment link. Nothing that makes them feel accused. Most clients just pay it.  
  [VISUAL: CALLOUT: WHAT THE CLIENT SEES: Here's the friendly day-three email as the client sees it. Short, warm, the amount, the date and the payment link. Nothing that makes them feel accused. Most cl]  
  [ON-SCREEN TEXT] WHAT THE CLIENT SEES
- **[4:34]** [VOICEOVER] Here are the three templates side by side. Each one adds a little more clarity, but never pressure. You'll find all three in the free kit, ready to paste.  
  [VISUAL: TABLE: Stage | Key line / Day 3 | A friendly reminder... here's the link; Day 10 | Could you let me know when to expect payment?; Day 21 | Please reply with a payment date, or tell me if there's an issue]  
  [ON-SCREEN TEXT] THE 3 TEMPLATES
- **[4:44]** [VOICEOVER] That last line, tell me if there's an issue, is magic. It turns silence into a conversation. Often the client was waiting on a purchase order or a missing detail, and one reply sorts it out. Emails go out. But how do you stop the same client getting two?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] TURN SILENCE INTO TALK

#### Step 5: update the sheet

- **[5:00]** [VOICEOVER] After each email, add one more module: Google Sheets, update a row. Set the last reminder column to three, ten or twenty-one, depending on the route. This is what stops repeats.  
  [VISUAL: SCREEN DEMO (Make): click; type Row: {{row number}}; type Last reminder: 3; output Row 2 updated]  
  [ON-SCREEN TEXT] 5: UPDATE THE ROW
- **[5:11]** [VOICEOVER] You can also add a notes column and have Make write the date the reminder went out. Then you have a full history for each invoice, which is handy if a client ever says they never heard from you.  
  [VISUAL: CALLOUT: Optional notes column: Add a column for the date each reminder was sent. Handy history for every invoice.]  
  [ON-SCREEN TEXT] KEEP A HISTORY
- **[5:24]** [VOICEOVER] The sheet is now your simple accounts dashboard. Unpaid, how late, and what was sent. All in one place. It looks right. But would you trust it with a real client yet?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] YOUR MINI DASHBOARD

#### Step 6: test it safely

- **[5:34]** [VOICEOVER] Now, before this goes anywhere near a real client, we test it. This step is not optional.  
  [VISUAL: CALLOUT: TEST FIRST. ALWAYS.: Now, before this goes anywhere near a real client, we test it. This step is not optional.]  
  [ON-SCREEN TEXT] TEST FIRST. ALWAYS.
- **[5:40]** [VOICEOVER] Add three fake invoices with your own email address: one five days late, one twelve days late, and one thirty days late. Then click run once in Make and watch what happens.  
  [VISUAL: SCREEN DEMO (Make): type Test rows: you@yourbusiness.com, due 5, 12 and 30 days ago; click; output Route 1: 1 email | Route 2: 1 email | Route 3: 1 email]  
  [ON-SCREEN TEXT] TEST WITH YOURSELF
- **[5:51]** [VOICEOVER] Check your inbox and the sheet. You should get three different emails, one of each stage, and the sheet should show three, ten and twenty-one. Then run it again. This time, nothing should send.  
  [VISUAL: TABLE: Check | Expected / First run | 3 different emails; Sheet | 3 / 10 / 21 filled in; Second run | No emails at all]  
  [ON-SCREEN TEXT] WHAT TO CHECK
- **[6:03]** [VOICEOVER] If the second run sends anything, a filter is wrong. Open the scenario's history, find which route fired, and fix that filter. It's always quicker to find it now than after a client gets two reminders. Test passed. So how does it run every day without you?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] IF IT REPEATS

#### Step 7: schedule it

- **[6:18]** [VOICEOVER] When the test passes, delete the fake rows and set the schedule. In the scenario settings, choose to run it once a day, at nine in the morning, so reminders arrive during working hours. Then switch it on.  
  [VISUAL: SCREEN DEMO (Make): click; type Run scenario: Every day at 09:00; click]  
  [ON-SCREEN TEXT] 7: SCHEDULE IT
- **[6:31]** [VOICEOVER] Nine in the morning on weekdays is a good default. Reminders that arrive at three in the morning feel automated, and those that land at nine feel like someone's at their desk. Small detail, real difference.  
  [VISUAL: CALLOUT: Send at 9 AM: Weekday mornings feel human. 3 AM emails feel like a robot.]  
  [ON-SCREEN TEXT] TIMING MATTERS
- **[6:43]** [VOICEOVER] And that's it. From tomorrow, your invoices chase themselves. You'll still see every email in your Gmail sent folder, so you always know exactly what each client received and when. The reminders run. But what makes people actually pay faster?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] THEY CHASE THEMSELVES

#### Make paying effortless

- **[6:56]** [VOICEOVER] The easier it is to pay, the faster people pay. So every reminder should include a payment link, not just bank details. Most invoicing and payment tools can create a link for each invoice, so add a payment link column to your sheet.  
  [VISUAL: CALLOUT: Add a payment link: Add a payment link column. The easier it is to pay, the faster people pay.]  
  [ON-SCREEN TEXT] ONE-CLICK PAYING
- **[7:11]** [VOICEOVER] Here's what to include in every reminder so the client can act in seconds: the invoice number, the amount, the original due date, the payment link, and your name. Anything they'd need to look up is a reason to put it off.  
  [VISUAL: TABLE: Include | Why / Invoice number | They can find it; Amount | No need to open it; Due date | Clear and factual; Payment link | Pay in one click; Your name | A real person]  
  [ON-SCREEN TEXT] WHAT TO INCLUDE
- **[7:25]** [VOICEOVER] Here's the improved day-three email with the payment link button. The client reads it on their phone, taps the link, and pays. No logging in to anything, no searching for bank details.  
  [VISUAL: SCREEN DEMO (Gmail): output Hi Ana, a friendly reminder: invoice 104, $850, due 2 January.; output Pay here in one click: (payment link)  Thanks so much, Sam]  
  [ON-SCREEN TEXT] PAY ON THE PHONE
- **[7:35]** [VOICEOVER] Every extra step between reading and paying costs you days. Remove them all. And what if something breaks one morning?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] REMOVE EVERY STEP

#### Common errors and quick fixes

- **[7:42]** [VOICEOVER] Here are the errors you're most likely to hit, and the fix for each. No rows found: the paid column has a typo, like yes with a space. Wrong days late: the due date is text, not a real date. Gmail failed: reconnect your Google account.  
  [VISUAL: TABLE: Error | Fix / No rows found | Check Paid? spelling exactly; Wrong days late | Make due date a real date; Gmail failed | Reconnect Google; Sends twice | Check Last reminder filter]  
  [ON-SCREEN TEXT] COMMON ERRORS
- **[7:58]** [VOICEOVER] Make keeps a history of every run, with the data each module saw. When something looks wrong, open the history, click the module, and look at the data. The answer is almost always right there.  
  [VISUAL: CALLOUT: The data never lies: Open the run history and click a module to see exactly what data it saw.]  
  [ON-SCREEN TEXT] USE THE HISTORY
- **[8:09]** [VOICEOVER] You can also add an error alert: if any module fails, Make can notify you by email. That way, you hear about a problem the same day, instead of discovering a month later that no reminders went out. So reminders are handled. But do you know where your money is each week?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] ADD AN ERROR ALERT

#### Bonus: a weekly cash summary

- **[8:27]** [VOICEOVER] Here's a bonus that business owners love. Add a second small scenario that runs every Monday morning and emails you a summary: how many invoices are unpaid, the total amount, and which ones are the most overdue.  
  [VISUAL: CALLOUT: Know your numbers: Every Monday: unpaid count, total owed and the most overdue invoices, in your inbox.]  
  [ON-SCREEN TEXT] BONUS: MONDAY SUMMARY
- **[8:39]** [VOICEOVER] It's the same search rows module, followed by a step that adds up the amounts, and a Gmail step to you. Here's an example of what the Monday email looks like.  
  [VISUAL: SCREEN DEMO (Gmail): output Subject: Cash check: 4 unpaid invoices, $3,150; output Most overdue: Lee, $1,200, 24 days (final reminder sent); output Ana, $850, 8 days (friendly reminder sent)]  
  [ON-SCREEN TEXT] THE MONDAY EMAIL
- **[8:50]** [VOICEOVER] If you want, add an AI step that turns the numbers into a short plain-English note, like the two clients you should call personally this week. Just make sure it only uses the numbers from the sheet.  
  [VISUAL: TABLE: Input | AI writes / Unpaid list | Who to call this week; Totals | One-line cash summary; Rule | Only use the sheet's numbers]  
  [ON-SCREEN TEXT] OPTIONAL AI NOTE
- **[9:02]** [VOICEOVER] Five minutes on Monday morning, and you always know exactly where your money is, and who to call before the week gets busy. But should the system handle every late payment?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] KNOW WHERE YOUR MONEY IS

#### Keep the human touch

- **[9:12]** [VOICEOVER] Automation handles the routine, but some situations need you. A long-standing client going through a rough patch. A dispute about the work. A client you're already talking to on the phone. For those, stop the automation for that invoice.  
  [VISUAL: CALLOUT: Human situations: Disputes, rough patches or ongoing calls: pause reminders for that invoice.]  
  [ON-SCREEN TEXT] KNOW WHEN TO STOP
- **[9:25]** [VOICEOVER] The easiest way is a pause column. Add a column called hold, and a filter that skips any row where hold is yes. Then you can pause any single client in one click, without touching the scenario.  
  [VISUAL: TABLE: Column | Effect / Hold? = Yes | Skips that invoice; Hold? = No | Normal reminders; Paid? = Yes | Stops for good]  
  [ON-SCREEN TEXT] THE HOLD COLUMN
- **[9:38]** [VOICEOVER] Automate the routine, keep the relationships. That's the whole philosophy. The system sends the reminders, and you make the phone calls that actually matter. So is all this worth an afternoon of your time?  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] ROUTINE vs RELATIONSHIPS

#### The time and money maths

- **[9:49]** [VOICEOVER] Let's be honest about the payoff, with an example. If you send around twenty reminders a month and each takes ten minutes to look up, write and send, that's over three hours. With the automation, it's close to zero.  
  [VISUAL: TABLE:  | Example / Reminders a month | 20; By hand | 10 min each; Total by hand | About 3.3 hours; With automation | Near zero]  
  [ON-SCREEN TEXT] TIME SAVED
- **[10:02]** [VOICEOVER] The bigger win is often cash flow. Reminders that go out on time, every time, tend to get invoices paid sooner. Your results depend on your clients, so track your average days to payment before and after.  
  [VISUAL: CALLOUT: Measure it: Track average days to payment before and after. On-time reminders usually help cash flow.]  
  [ON-SCREEN TEXT] CASH FLOW
- **[10:15]** [VOICEOVER] Even one invoice paid two weeks sooner can matter more than the time saved. For a small business, cash in the bank this month is what keeps everything else running. Still got questions? Here are the ones people ask most.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] PAID SOONER

#### Your questions, then the recap

- **[10:28]** [VOICEOVER] Quick questions about invoice reminders. First: won't automatic reminders annoy my clients? Not when they're polite, well timed and correct. Most clients appreciate a friendly nudge. What annoys people is a wrong reminder, which is why the paid check matters.  
  [VISUAL: CALLOUT: Not if it's polite and right: Polite, well-timed, correct reminders rarely annoy. Wrong ones do, so check paid status first.]  
  [ON-SCREEN TEXT] WILL IT ANNOY CLIENTS?
- **[10:41]** [VOICEOVER] Second: what if a client has already paid? That's exactly why the scenario checks the Paid column before every reminder. Update it the day money arrives, and no paid client gets chased.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] MARK IT PAID SAME DAY
- **[10:52]** [VOICEOVER] Third: can it work with my accounting software? Make connects with many accounting and invoicing apps, so you may be able to read invoices directly instead of using a sheet. Check Make's app list for yours.  
  [VISUAL: CALLOUT: Check Make's app list: Make connects to many invoicing apps. Check whether yours is on the list.]  
  [ON-SCREEN TEXT] YOUR ACCOUNTING APP
- **[11:04]** [VOICEOVER] Fourth: when should I call instead? If an invoice is more than a few weeks late after the reminders, pick up the phone. Automation handles the routine, you handle the relationships.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] LATE? PICK UP THE PHONE
- **[11:15]** [VOICEOVER] And a final tip: send the first reminder a few days before the due date, not after. A friendly heads-up that payment is coming due gets many invoices paid on time without ever feeling like chasing. And keep the tone warm in every message. A reminder that says thanks for your business, here's a quick note that the invoice is due soon, protects the relationship while it gets you paid.  
  [VISUAL: CALLOUT: A friendly heads-up: A reminder before the due date often gets paid on time, with no chasing.]  
  [ON-SCREEN TEXT] REMIND BEFORE IT'S LATE
- **[11:38]** [VOICEOVER] Let's recap. A Google Sheet with invoices. A Make scenario that searches unpaid rows, works out days late, and routes to three stages. Gmail sends the email. The sheet is updated. Tested, scheduled for nine every morning.  
  [VISUAL: DIAGRAM: Sheet > Search unpaid > Router > Gmail > Update row > Daily 9 AM]  
  [ON-SCREEN TEXT] THE RECAP
- **[11:50]** [VOICEOVER] The full kit is free in the description and the pinned comment: the sheet columns, every scenario step and all three email templates. Copy it, change the brackets, and build it this week.  
  [VISUAL: CALLOUT: Free kit: Sheet layout, scenario steps and 3 templates. In the description and the pinned comment.]  
  [ON-SCREEN TEXT] KIT IN DESCRIPTION
- **[12:01]** [VOICEOVER] Here's your plan for this week. Today, set up the sheet and add your open invoices. Tomorrow, build the scenario and test it with your own email. Then schedule it, and next Monday, set up the weekly cash summary.  
  [VISUAL: TABLE: When | Do this / Today | Sheet + open invoices; Tomorrow | Build and test the scenario; Then | Schedule for 9 AM; Next Monday | Add the cash summary]  
  [ON-SCREEN TEXT] YOUR WEEK
- **[12:14]** [VOICEOVER] Build it once, and you'll never write an awkward chase email again. Your future self will say thank you.  
  [VISUAL: NEXO (presenter cutaway)]  
  [ON-SCREEN TEXT] NEVER CHASE AGAIN

### SEO description

```
A practical business automation: polite invoice reminders that send themselves. A Google Sheet tracks invoices, a Make scenario checks every morning, and Gmail sends a friendly reminder on day 3, a firmer one on day 10 and a final ask on day 21, then marks the sheet. Free kit with the sheet layout, scenario steps and all three email templates below.

FREE: Invoice reminder kit (sheet, scenario, 3 templates) (copy it, replace the parts in brackets)
INVOICE REMINDER KIT (Make + Google Sheets + Gmail)
SHEET COLUMNS: Invoice no | Client | Email | Amount | Due date | Paid? (Yes/No) | Last reminder (0/3/10/21)

MAKE SCENARIO (runs once a day):
1) Schedule: every day at 9:00
2) Google Sheets: Search rows where Paid? = No
3) Set a variable: days overdue = today minus Due date
4) Router with 3 routes + filters: 3-9 days and Last reminder < 3 > friendly; 10-20 days and < 10 > firmer; 21+ days and < 21 > final
5) Gmail: Send an email (the matching template)
6) Google Sheets: Update row, Last reminder = 3 / 10 / 21

TEMPLATES:
DAY 3: Hi (Client), a friendly reminder that invoice (no) for (amount) was due on (date). Here's the payment link: (link). Thanks so much!
DAY 10: Hi (Client), following up on invoice (no) for (amount), now 10 days overdue. Could you let me know when we can expect payment? Link: (link).
DAY 21: Hi (Client), invoice (no) for (amount) is now 3 weeks overdue. Please reply with a payment date, or let me know if there's an issue I can help with.

SAFETY: test with your own email first; stop the scenario for any client you're talking to directly; never automate threats or fees.

Chapters:
0:00 The money you're leaving waiting
0:49 The three reminder stages
1:37 Step 1: the invoice sheet
2:28 Step 2: create the Make scenario
3:27 Step 3: the router and filters
4:10 Step 4: the emails
5:00 Step 5: update the sheet
5:34 Step 6: test it safely
6:18 Step 7: schedule it
6:56 Make paying effortless
7:42 Common errors and quick fixes
8:27 Bonus: a weekly cash summary
9:12 Keep the human touch
9:49 The time and money maths
10:28 Your questions, then the recap

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)

New AI and automation videos every week: https://www.youtube.com/channel/UCzTD0vWuO8pitnFHdBJNwEw?sub_confirmation=1

Made with AI: the script, the voice and Nexo the 3D robot host are AI-generated. Tool features change often, so check the tool's own site before you rely on a tip. On-screen app screens are illustrated examples, not recordings.

#AI #AItools #automation
```

### Pinned comment

```
FREE Invoice reminder kit (sheet, scenario, 3 templates):
INVOICE REMINDER KIT (Make + Google Sheets + Gmail)
SHEET COLUMNS: Invoice no | Client | Email | Amount | Due date | Paid? (Yes/No) | Last reminder (0/3/10/21)

MAKE SCENARIO (runs once a day):
1) Schedule: every day at 9:00
2) Google Sheets: Search rows where Paid? = No
3) Set a variable: days overdue = today minus Due date
4) Router with 3 routes + filters: 3-9 days and Last reminder < 3 > friendly; 10-20 days and < 10 > firmer; 21+ days and < 21 > final
5) Gmail: Send an email (the matching template)
6) Google Sheets: Update row, Last reminder = 3 / 10 / 21

TEMPLATES:
DAY 3: Hi (Client), a friendly reminder that invoice (no) for (amount) was due on (date). Here's the payment link: (link). Thanks so much!
DAY 10: Hi (Client), following up on invoice (no) for (amount), now 10 days overdue. Could you let me know when we can expect payment? Link: (link).
DAY 21: Hi (Client), invoice (no) for (amount) is now 3 weeks overdue. Please reply with a payment date, or let me know if there's an issue I can help with.

SAFETY: test with your own email first; stop the scenario for any client you're talking to directly; never automate threats or fees.

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)

What's the longest a client has made you wait for payment?
```

## Trailer: 9:16 vertical video (Short + Reel + FB Reel) (about 38 s, 110 words)

**Title:** Late invoices, chased automatically  
**Comment keyword:** PAID  
**Featured tool:** Make

**Related video (set in Studio):** This long video (the trailer's Related video)

| Time | [VOICEOVER] | [VISUAL/CAMERA] | [ON-SCREEN TEXT] | [SFX] |
|---|---|---|---|---|
| 0-4s | Invoice three days late. The polite reminder already went out. Who sent it? | nexo_closeup, zoom 1.0x to 1.12x | REMINDER: ALREADY SENT | bass |
| 4-9s | Not you. One Google Sheet and one Make scenario. So how does it know? | nexo_wide, zoom 1.12x to 1.0x | SHEET + MAKE | whoosh |
| 9-12s | Every morning, Make checks which invoices are unpaid. | numbered_point, zoom 1.0x to 1.12x | 1: DAILY CHECK | pop |
| 12-16s | Three days late? A friendly reminder goes out on its own. | text_overlay, zoom 1.12x to 1.0x | DAY 3: FRIENDLY | whoosh |
| 16-20s | But what if they still don't pay? Does it just keep nagging? | nexo_closeup, zoom 1.0x to 1.12x | STILL UNPAID? | whoosh |
| 20-24s | No. Day ten gets firmer. Day twenty-one asks for a payment date. | numbered_point, zoom 1.12x to 1.0x | 2: DAY 10 + DAY 21 | pop |
| 24-28s | Then it marks the sheet, so nobody gets chased twice. | screen_mockup: types "Invoice 104 | Ana | $850 | Due Jan 2 | Paid? No | Last reminder: 10", reply "Updated: Last reminder = 10. Next check tomorrow 9:00.", zoom 1.0x to 1.12x | 3: MARKS THE SHEET | click |
| 28-32s | You stop being the bad guy. The system does it, politely. | side_by_side: YOU "You, awkwardly, every week" vs SYSTEM "A polite system, every morning", zoom 1.12x to 1.0x | YOU vs SYSTEM | whoosh |
| 32-35s | Next late invoice? Already chased. Full build on our channel. | nexo_wide, zoom 1.0x to 1.12x | FULL BUILD ON CHANNEL | ding |
| 35-38s | Steps are in the description. Comment PAID for more. | comment_keyword_card, zoom 1.12x to 1.0x | COMMENT "PAID" | ding |

**Copy-paste asset (Invoice reminder kit):**

```
1) Google Sheet: Invoice | Client | Email | Amount | Due | Paid? | Last reminder
2) Make: run daily at 9:00
3) Search rows where Paid? = No
4) Router: day 3 friendly, day 10 firmer, day 21 final
5) Gmail: send the matching template
6) Update row: Last reminder
Test with your own email first.
```

**YouTube description:**

```
Automate polite invoice reminders with Make, Google Sheets and Gmail: friendly on day 3, firmer on day 10, a final ask on day 21. Kit below; full build on our channel.

Steps: Invoice reminder kit
1) Google Sheet: Invoice | Client | Email | Amount | Due | Paid? | Last reminder
2) Make: run daily at 9:00
3) Search rows where Paid? = No
4) Router: day 3 friendly, day 10 firmer, day 21 final
5) Gmail: send the matching template
6) Update row: Last reminder
Test with your own email first.

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)

How many unpaid invoices do you have right now?

New AI and automation tips every day: https://www.youtube.com/channel/UCzTD0vWuO8pitnFHdBJNwEw?sub_confirmation=1
Reels on Facebook: https://www.facebook.com/AInAutomate

Made with AI: the script, the voice and Nexo the 3D robot host are AI-generated. Tool features change often, so check the tool's own site before you rely on a tip.

#AI #AItools #automation #shorts
```

**YouTube pinned comment (pin it in Studio once the Short is public):**

```
Invoice reminder kit:
1) Google Sheet: Invoice | Client | Email | Amount | Due | Paid? | Last reminder
2) Make: run daily at 9:00
3) Search rows where Paid? = No
4) Router: day 3 friendly, day 10 firmer, day 21 final
5) Gmail: send the matching template
6) Update row: Last reminder
Test with your own email first.

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)

How many unpaid invoices do you have right now?
```

**Instagram caption** (keep the first line only once the ManyChat automation for this keyword is live):

```
Invoice three days late. The polite reminder already went out. Who sent it?

Comment PAID and I'll DM you the invoice reminder kit. Or copy it right here:

1) Google Sheet: Invoice | Client | Email | Amount | Due | Paid? | Last reminder
2) Make: run daily at 9:00
3) Search rows where Paid? = No
4) Router: day 3 friendly, day 10 firmer, day 21 final
5) Gmail: send the matching template
6) Update row: Last reminder
Test with your own email first.

How many unpaid invoices do you have right now?

Made with AI: script, voice and Nexo the robot host are AI-generated.
#AI #AItools #automation #productivity
```

**ManyChat (Instagram, keyword PAID): public reply to the comment:**

```
Sent! Check your DMs for the invoice reminder kit.
```

**ManyChat DM:**

```
Here's the invoice reminder kit from the video:

1) Google Sheet: Invoice | Client | Email | Amount | Due | Paid? | Last reminder
2) Make: run daily at 9:00
3) Search rows where Paid? = No
4) Router: day 3 friendly, day 10 firmer, day 21 final
5) Gmail: send the matching template
6) Update row: Last reminder
Test with your own email first.

Replace the (brackets) with your details. Full walkthroughs: https://www.youtube.com/channel/UCzTD0vWuO8pitnFHdBJNwEw

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)
```

**Facebook Reel caption:**

```
Small business owners: late invoices hurt cash flow. Here's a polite system that chases them for you.

Grab the invoice reminder kit in the first comment.

How many unpaid invoices do you have right now?

Made with AI: script, voice and Nexo the robot host are AI-generated.

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)
```

**Facebook first comment:**

```
Invoice reminder kit:

1) Google Sheet: Invoice | Client | Email | Amount | Due | Paid? | Last reminder
2) Make: run daily at 9:00
3) Search rows where Paid? = No
4) Router: day 3 friendly, day 10 firmer, day 21 final
5) Gmail: send the matching template
6) Update row: Last reminder
Test with your own email first.

More like this: https://www.youtube.com/channel/UCzTD0vWuO8pitnFHdBJNwEw

Try Make: https://www.make.com/en/register?pc=ainautomate (affiliate link: I may earn a small commission at no extra cost to you)
```

