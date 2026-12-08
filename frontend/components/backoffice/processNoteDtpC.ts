// Fund Horizon Process Note - web data draft.
// Source: "Fund Horizon - Backoffice - Desktop Procedure" (DTP), 237 pages,
// created by Debabrata Mukherjee, last revision 7 December 2026, Version 1.0.
// Every step below comes from the DTP text. Figures are quoted only where the
// DTP gives them. No market content (no Nifty hero, index tiles, Breadth,
// Flows, Biggest moves, Sectors today) and no password or credential appears.
// Simple English only; every label is explained on first use.

// Chunk C: phases 6 to 8 (Operations, Risk Profiling, Academy).
// Split from dtp-data.ts; ids, titles and bodies are copied exactly.
// Keep this file under 100KB so it fits one connector push.

import type { ProcessNotePhase } from "./processNoteDtp";

export const PROCESS_NOTE_PHASES_C: ProcessNotePhase[] = [
  {
    id: "p6",
    number: 6,
    title: "Operations",
    dtpPage: 149,
    href: "https://fundhorizon.website/backoffice/operations",
    intro: "Operations is the backoffice workbench. It holds four current tools (Form filling, Calculators, Download content, Sent emails) and two archived tools (Valuation, Paperwork). This chapter walks through each tool in the order it appears on the page. Every step is followed by its own screenshot of the live page, with one red box on the control that step describes. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "6.1",
        number: "6.1",
        title: "Open Operations",
        steps: [
          { id: "6.1-a", title: "Click OPERATIONS in the top navigation", body: "The Operations page opens at https://fundhorizon.website/backoffice/operations. The Operations page lists the firm's working tools. It is the single starting point for all paperwork, so staff do not hunt through other pages. Open the page and read the four tool cards before starting any task." },
          { id: "6.1-b", title: "Read YOUR WORKSPACE: 4 tools", body: "The page shows YOUR WORKSPACE with 4 tools: 01 Form filling, 02 Calculators, 03 Download content, 04 Sent emails. The number 4 is a count of the current tools. More tools is not better here: these are the four live tools, and the two older tools sit under archived tools." },
          { id: "6.1-c", title: "Click Open Form filling on the 01 Form filling card", body: "This opens Form filling, the tool for filling client forms. Form filling is where the daily paperwork starts." },
        ],
      },
      {
        id: "6.2",
        number: "6.2",
        title: "Form filling - Updates",
        steps: [
          { id: "6.2-a", title: "Form filling opens on the Updates tab", body: "The Updates tab is the home of Form filling. It shows what the team has done in the last 7 days, so a quick glance tells whether anything needs attention." },
          { id: "6.2-b", title: "Read the four panels for the last 7 days, all 0", body: "Four panels show the last 7 days, all 0: NEW RECORDS, FORMS FILLED, RISK PROFILES DONE, SIPS DUE (30 DAYS). A SIP is a Systematic Investment Plan, a fixed monthly investment. The counts show whether work is flowing. Higher FORMS FILLED and RISK PROFILES DONE mean more client work completed; a higher SIPS DUE count means more SIPs are coming up for payment and need checking. On the live page all four panels read 0, so no form, risk profile or SIP needed attention in the last 7 days. If a panel shows a number above 0, open it and check the items." },
          { id: "6.2-c", title: "Read Recent updates and Upcoming SIPs", body: "Recent updates shows Nothing yet. Upcoming SIPs next 30 days shows No SIPs due. These two panels list the latest activity and the SIPs coming up for payment in the next 30 days, so an empty panel means nothing is waiting." },
          { id: "6.2-d", title: "Click Upload your own PDF - Fill and Sign to start a form", body: "Fill and Sign means fill a PDF form on screen and sign it digitally, instead of printing it. Use this button at the top of the page to start a form." },
        ],
      },
      {
        id: "6.3",
        number: "6.3",
        title: "Form filling - Start a task",
        steps: [
          { id: "6.3-a", title: "Click Start a task", body: "Start a task lists the forms the team uses most. Most client requests need a standard form, and starting here picks the right one instead of guessing." },
          { id: "6.3-b", title: "Read MOST USED BY YOUR TEAM: four forms", body: "MOST USED BY YOUR TEAM lists four forms, each with a Fill and Sign button: CAMS Bank Accounts Registration Form (PDF), CAMS Nomination Form (PDF), CAMSKRA KYC Form (CKYC / Non-Individual), CAMS Email / Mobile Updation and Family Declaration Form. CAMS and KFintech are RTAs, Registrar and Transfer Agents, the companies that keep mutual fund records and process transactions. KYC is Know Your Customer, the identity proof the law requires before investing. CKYC is Central KYC, one KYC record shared across financial firms. Picking the wrong form wastes days, because the RTA rejects it." },
          { id: "6.3-c", title: "Read What are you doing today? Eight categories", body: "Under What are you doing today? there are eight categories: New Purchase / SIP 125 forms, Bank and NACH Change 67, Nomination 15, Transmission (Death Claim) 52, KYC and FATCA 82, Contact / Folio Update 38, PMS Onboarding (Stallion) 3, Distributor - Internal 13. A folio is the account number a client holds with a fund. FATCA is the US tax declaration about foreign tax status. NACH is the National Automated Clearing House, the bank auto-debit system that takes SIP money from a client's bank account. Nomination names who receives the investment if the investor dies. Transmission moves the units to the nominee or heir after a death. The numbers beside each category are counts of forms in that group, not a ranking; a bigger count only means more form types exist there. KYC and FATCA has 82 forms, the largest group, because every investor needs identity and tax papers; PMS Onboarding (Stallion) has only 3, because only three Stallion PMS forms exist. Click the category that matches the client's request, then the form inside it." },
          { id: "6.3-d", title: "Click New Purchase / SIP", body: "Click New Purchase / SIP to open the forms for a new purchase or a new SIP. This is the category for a client who wants to buy a fund or start a monthly investment." },
        ],
      },
      {
        id: "6.4",
        number: "6.4",
        title: "Form filling - Forms library",
        steps: [
          { id: "6.4-a", title: "Click Forms library: Showing 489 of 489 forms", body: "The Forms library holds every standard form in one place: 489 forms. The library shows Showing 489 of 489 forms, meaning all 489 forms are listed and none are hidden by a filter. AMC is an Asset Management Company, the company that runs a mutual fund. When a task needs a form that is not in the most-used list, search here instead of hunting on AMC websites." },
          { id: "6.4-b", title: "Type in the Search box to find a form by name", body: "One search finds any form by name, source or category, which is faster than opening each AMC site. Type the form name in Search, then open the form from the results. Fewer results after a search is better, because it means the search narrowed to the right form; 489 results means no filter is applied yet." },
          { id: "6.4-c", title: "Read the SOURCE checkboxes, all ticked", body: "SOURCE checkboxes, all ticked: CAMS 41, KFintech 80, AMC 364, Stallion 4. The SOURCE counts add up to the total, CAMS 41 + KFintech 80 + AMC 364 + Stallion 4 = 489, so ticking all four boxes shows everything. Untick a source to hide its forms." },
          { id: "6.4-d", title: "Read the groups on the right", body: "The groups on the right list Bank mandate and payments 67, Nomination 15, Contact and folio updates 38, KYC and compliance 82, Transmission and incapacitation 52, Distributor 13, Transactions 40, PMS (Stallion) 3, Account opening 8, SIP / STP / SWP 85, Other forms 13. STP is a Systematic Transfer Plan, moving money between funds on a schedule. SWP is a Systematic Withdrawal Plan, taking a fixed amount out each month. These groups sort the 489 forms by what they are for, so pick the group that matches the task." },
        ],
      },
      {
        id: "6.5",
        number: "6.5",
        title: "Form filling - Filings register",
        steps: [
          { id: "6.5-a", title: "Click Filings register", body: "The Filings register is the automatic log of every form the team has filled. It is the audit trail: proof of what was filed, for whom, and where it stands." },
          { id: "6.5-b", title: "Read the register table columns", body: "The register table has the columns DATE, FORM, CLIENT / FOLIO, FILLED BY, STATUS, ACTIONS. Every Fill and Sign is recorded here and in the household's CRM activity. When a client asks did you file my form?, the register answers it with a date and a status instead of memory." },
          { id: "6.5-c", title: "Read the register: No filings yet", body: "The register shows No filings yet. On the live page the register reads No filings yet, so there is nothing to move along yet." },
          { id: "6.5-d", title: "Read the note under the table: the status flow", body: "The note under the table reads: Use Update status to move a filing along: Downloaded, Submitted to RTA, Ack received. The flow is Downloaded, then Submitted to RTA, then Ack received, where Ack is the acknowledgement from the RTA that it has the form. A filing moving forward through the status flow is better. A filing stuck at Downloaded means it was never sent. Use Update status to move a filing to its next stage after each step is done." },
        ],
      },
      {
        id: "6.6",
        number: "6.6",
        title: "Form filling - Client report",
        steps: [
          { id: "6.6-a", title: "Click Client report", body: "Client report builds the monthly portfolio valuation report that goes to a client. Instead of separate statements from each provider, the client gets one branded Fund Horizon report. One report answers the client's only real question, how is my money doing?, with numbers instead of a pile of statements." },
          { id: "6.6-b", title: "Read WHAT YOU CAN UPLOAD", body: "WHAT YOU CAN UPLOAD lists CAS from CAMS, KFintech, NSDL or CDSL; FundsIndia folio-wise or transaction-wise valuation; ProAffluence mutual fund summary or transaction report; PMS statements and factsheets; Direct equity holdings; Excel, CSV, Word, or scanned images (read with OCR). CAS is a Consolidated Account Statement, one statement covering all of a client's mutual fund holdings. OCR is Optical Character Recognition, reading text from scanned images. PMS is Portfolio Management Service, a managed portfolio for larger investors. NSDL and CDSL are the two depositories that hold shares and units electronically." },
          { id: "6.6-c", title: "Read WHAT YOU GET", body: "WHAT YOU GET lists Exact XIRR and investment timeframe; Asset and category allocation; Comparison with four Nifty indices; Capture ratios, drawdowns and stress tests; One consolidated Fund Horizon report. XIRR is the Extended Internal Rate of Return, the annualised return that accounts for the exact dates money went in and out, so it is the fairest single measure of how a client's money performed. A capture ratio shows how much of the market's rise and fall the portfolio captured. A drawdown is the fall from a peak value. A stress test shows what the portfolio would have done in a market crash. A higher XIRR is better, because it means more return per year; a smaller drawdown is better, because it means the portfolio fell less. The History tab shows a real built report for Nithya Karthik with XIRR 8.11%, which is the kind of figure this page produces." },
          { id: "6.6-d", title: "Click Upload statements and factsheets", body: "Click Upload statements and factsheets and pick the client's statements. This starts the report build." },
        ],
      },
      {
        id: "6.7",
        number: "6.7",
        title: "Form filling - Client report 2.0",
        steps: [
          { id: "6.7-a", title: "Click Client report 2.0", body: "Client report 2.0 is the newer version of the client report. It is used when the figures are already final in a Summary Report workbook, so the site uses them unchanged instead of re-reading statements." },
          { id: "6.7-b", title: "Read the page: Upload the Summary Report .xlsx", body: "The page says: Upload the Summary Report .xlsx. Its figures are used unchanged. It also accepts PDF, Word, PowerPoint, Markdown, CSV, HTML, text and images. When the workbook figures are already checked and final, re-parsing statements can only add errors, so this version skips that step. One workbook with final figures is better than many statements, because there is only one source of truth." },
          { id: "6.7-c", title: "Under Workbook (.xlsx) or any statement, click Choose files", body: "Click Choose files and pick the workbook. Choose the workbook first, then add supporting statements if needed." },
          { id: "6.7-d", title: "Under Supporting statements, click Add statements", body: "Click Add statements to attach more files. Add supporting statements if the workbook needs backing papers." },
          { id: "6.7-e", title: "Note: Build report stays greyed out until a file is uploaded", body: "Build report stays greyed out until a file is uploaded. The page says Upload a file to build and the Build report button stays greyed out until a file is uploaded, so nothing can be built by mistake with no data. Choose a file first, then build." },
        ],
      },
      {
        id: "6.8",
        number: "6.8",
        title: "Form filling - n8n",
        steps: [
          { id: "6.8-a", title: "Click the n8n tab", body: "The n8n tab is where statements are uploaded for the n8n automation. n8n is the automation tool that reads the files, builds each report and emails it to the client. The monthly auto-run is paused, so reports are only built by manual runs." },
          { id: "6.8-b", title: "Read the STATUS panel", body: "The STATUS panel reads n8n is running, Workflow: Monthly client report, Monthly auto-run: Paused, manual runs only. Staff check this before uploading, so they know the workflow is alive but will not run by itself. Running is better than stopped, because a stopped workflow builds nothing; Paused, manual runs only means a person must start each run. Read the status first, then upload. Do not click Run monthly report now; the monthly auto-run is paused by decision." },
          { id: "6.8-c", title: "Read the WAITING FOR A MANUAL RUN (39) list", body: "The WAITING FOR A MANUAL RUN (39) list below it shows the files uploaded 01/12/2026 to 04/12/2026. The list shows 39 files uploaded 01/12/2026 to 04/12/2026, so 39 files are waiting for a person to start a run." },
          { id: "6.8-d", title: "In UPLOAD STATEMENTS FOR N8N, click Choose files", body: "UPLOAD STATEMENTS FOR N8N takes the client's statement files. n8n can only build reports from files it has, so uploading is the first step of every report. Click Choose files and pick the statements." },
          { id: "6.8-e", title: "If a file is encrypted, type its password in PDF password (if any)", body: "A PDF password is the password of an encrypted CAS file, needed to open it. Type the PDF password only if a file is encrypted." },
          { id: "6.8-f", title: "Stay inside the limits: up to 20 files, 15 MB each", body: "Up to 20 files, 15 MB each. The limits are fixed, so stay inside them. The waiting list holds files from 01/12/2026 to 04/12/2026, including a 906 KB Nithya Karthik file and a 5.7 MB Ruchi Nagar Buckshee Family file, both inside the 15 MB limit." },
          { id: "6.8-g", title: "After choosing files, click Upload and start n8n", body: "Upload and start n8n sends the chosen files into the workflow. Choosing files alone does nothing; this button starts the work. Click the button only after the files are chosen." },
          { id: "6.8-h", title: "Note: the button stays greyed out until a file is chosen", body: "The button stays greyed out until a file is chosen. This is a guard, not a fault; it stops an empty run." },
          { id: "6.8-i", title: "Scroll to the bottom of the n8n tab", body: "Scroll to the bottom of the n8n tab to find LAST REPORT SENT, which shows whether any report has gone out yet." },
          { id: "6.8-j", title: "Read LAST REPORT SENT: No report has been sent yet", body: "LAST REPORT SENT reads No report has been sent yet. It is the delivery proof; staff check it before telling a client a report was sent. A date and time here is better than No report has been sent yet, because it means a report reached a client. On the live page it reads No report has been sent yet, so no client has received a report from this workflow yet. If it still reads that after a manual run, check the run log before promising the client anything." },
        ],
      },
      {
        id: "6.9",
        number: "6.9",
        title: "Form filling - Portfolio review",
        steps: [
          { id: "6.9-a", title: "Click Portfolio review", body: "Portfolio review compares a client's portfolio with the market. It is the working page for a review meeting: it shows what the client holds, how it performed, and what to discuss." },
          { id: "6.9-b", title: "Click Upload statements and scrape data, and pick a transaction-wise report", body: "Click Upload statements and scrape data and pick a transaction-wise portfolio valuation report. The page scrapes holdings from an uploaded statement, then shows live NAV dates, FH scores and Buy / Hold / Sell signals, capture ratios, worst falls, same-instalment Nifty comparisons, observations and a stress test. NAV is Net Asset Value, the per-unit price of a fund. The FH Score rates a fund out of 100; the signal tells whether to buy, hold or sell it. A transaction-wise valuation lists every buy and sell; a folio-wise one lists holdings only. The review needs transactions to compute returns, so a folio-wise file is not enough. The page warns Please upload a transaction-wise portfolio valuation report, not a folio-wise report, so uploading the wrong type stops the review before it starts." },
          { id: "6.9-c", title: "Type the client name and pick the Valuation date", body: "Type the client name in Client name and pick the Valuation date. These two fields say whose portfolio this is and which date the review is for." },
          { id: "6.9-d", title: "Type a fund name or scheme code in the fund-search box", body: "Type a fund name or scheme code in the fund-search box to find one fund inside the uploaded portfolio." },
          { id: "6.9-e", title: "Note: Download PDF and Save to client CRM stay greyed out until a client is picked", body: "Download PDF and Save to client CRM stay greyed out until a client is picked. Pick the client first, then these buttons become available." },
          { id: "6.9-f", title: "Check the PDF options: branding ticked, email unticked", body: "Do you want Fund Horizon branding on the PDF? is ticked. Also email the PDF to the client is unticked. A higher FH Score is better; a Buy signal is better than Hold, and Hold is better than Sell. A smaller worst fall is better, because it means the portfolio fell less in bad times." },
        ],
      },
      {
        id: "6.10",
        number: "6.10",
        title: "Form filling - History",
        steps: [
          { id: "6.10-a", title: "Click History", body: "History is the audit trail of every client report the site has built. It keeps the input files, how each was read, the warnings, the totals and the engine version that produced them." },
          { id: "6.10-b", title: "Search for a client or file, and click Refresh", body: "Type a client or file name in the Search client or file name box. Click Refresh to reload the list. Search for the client, open the row, and clear the warnings before sending the report." },
          { id: "6.10-c", title: "Read the table columns", body: "The table columns are When, By, Client, Files, Invested (Rs), Current value (Rs), XIRR, Warnings, Engine, Review. Each row is one built report. Invested is the money the client put in; Current value is what it is worth now; XIRR is the annualised return counting the exact dates of each cash flow. Warnings are checks that flagged something to look at. Engine is the report engine version that produced the report. A higher current value than invested is better, because it means a gain; a higher XIRR is better; fewer warnings is better, because each warning is something to check; Not reviewed is worse than reviewed." },
          { id: "6.10-d", title: "Read the latest row: Nithya Karthik, 04/12/2026, XIRR 8.11%", body: "The latest row reads 04/12/2026 23:21 IST, Admin, Nithya Karthik, 5 files, invested Rs 10,77,67,119.39, current Rs 11,63,39,046.66, XIRR 8.11%, 24 warnings. The gain is Rs 11,63,39,046.66 minus Rs 10,77,67,119.39 = Rs 85,72,500.27, and the 8.11% XIRR says that gain is about 8.11% a year on the money and the dates involved. Staff check here what was built, for whom, and whether it was reviewed." },
        ],
      },
      {
        id: "6.11",
        number: "6.11",
        title: "Calculators",
        steps: [
          { id: "6.11-a", title: "From the Operations page, open the 02 Calculators card", body: "Calculators is the toolkit of 31 financial calculators. Each one answers one client question with numbers, and each opens in a new tab so the Operations page stays open." },
          { id: "6.11-b", title: "Read YOUR TOOLKIT: 31 tools", body: "The Financial calculators page shows YOUR TOOLKIT with 31 tools. SIP is a Systematic Investment Plan, a fixed monthly investment. A step-up SIP rises by a fixed percent each year. SWP is a Systematic Withdrawal Plan, a fixed monthly withdrawal. CAGR is the Compound Annual Growth Rate, the steady yearly growth rate. EMI is the Equated Monthly Instalment, the fixed monthly loan payment. FD is a Fixed Deposit, RD a Recurring Deposit, PPF the Public Provident Fund, NPS the National Pension System, SSY the Sukanya Samriddhi Yojana. XIRR is the annualised return counting cash-flow dates. A lumpsum is a one-time investment. A client asking what will my SIP be worth? or how long will my money last? gets an answer in seconds instead of a spreadsheet built by hand." },
          { id: "6.11-c", title: "Use the category buttons to narrow the list", body: "Use the category buttons to narrow the list: All categories, SIP and investing, Goal planning, Withdrawals, Returns and allocation, Loans and deposits, Tax, Planning, PMS, Protection, Reset filters. The categories show the size of each group, for example SIP and investing holds the SIP, step-up SIP and SIP-target calculators, so picking that category narrows 31 tools to the few that answer a SIP question. Pick a category, then click Open on the calculator that matches the client's question." },
          { id: "6.11-d", title: "Click Open SIP value on the 01 SIP value card", body: "Click Open SIP value on the 01 SIP value card. The calculator opens in a new tab. For a SIP value calculator, a higher future value is better. For Cost of delay, a bigger number is worse, because it shows how much waiting costs. For a loan EMI, a lower monthly payment is easier on the client." },
          { id: "6.11-e", title: "Read the 31 tools, in the order they appear", body: "The 31 tools, in the order they appear on the page, are: 01 SIP value, 02 Step-up SIP, 03 SIP to reach a target, 04 Financial goal, 05 Child education, 06 Retirement, 07 SWP - how long will it last, 08 SWP - monthly income, 09 SIP vs lumpsum, 10 Lumpsum value, 11 Lumpsum needed, 12 Cost of delay, 13 Emergency fund, 14 Inflation - future value, 15 Inflation - past value, 16 Goal with inflation, 17 CAGR, 18 XIRR, 19 Portfolio XIRR, 20 Loan EMI, 21 FD maturity, 22 RD maturity, 23 PPF, 24 NPS, 25 SSY, 26 Capital gains tax, 27 Stallion - PMS target, 28 Portfolio allocation, 29 Portfolio rebalancing, 30 Term insurance, 31 Health insurance. Inflation is the rise in prices over time; the inflation calculators show what money will be worth after prices rise." },
        ],
      },
      {
        id: "6.12",
        number: "6.12",
        title: "Download content",
        steps: [
          { id: "6.12-a", title: "From the Operations page, open the 03 Download content card", body: "Download content saves a video or audio from a link. Staff use it to keep training or webinar content for offline use." },
          { id: "6.12-b", title: "Paste a link in the Link box", body: "Paste a link in the Link box. A saved copy plays without the internet and cannot disappear if the link is taken down." },
          { id: "6.12-c", title: "Pick the Type: Video, Audio only, or Video without sound", body: "Type is Video, Audio only, or Video without sound. For audio-only listening, Audio only is better because the file is far smaller." },
          { id: "6.12-d", title: "Pick the Quality: Best, 2160p, 1440p, 1080p, 720p, 480p, or 360p", body: "Quality is the video resolution: 1080p is Full HD, 2160p is 4K and sharper, 360p is the smallest and lightest. Higher quality is sharper but the file is bigger and slower to download; Best picks the highest quality the source offers." },
          { id: "6.12-e", title: "Note: Get file stays greyed out until a link is pasted", body: "Get file stays greyed out until a link is pasted. Paste the link first; Get file stays greyed out until a link is pasted, so nothing downloads by mistake." },
        ],
      },
      {
        id: "6.13",
        number: "6.13",
        title: "Sent emails",
        steps: [
          { id: "6.13-a", title: "From the Operations page, open the 04 Sent emails card", body: "Sent emails is the log of emails sent from the backoffice. Staff check it before writing to a client, so they do not repeat a message that already went out." },
          { id: "6.13-b", title: "Read the table columns: SENT, CLIENT, SUBJECT, DETAILS", body: "The table has the columns SENT, CLIENT, SUBJECT, DETAILS. SENT is the date and time the email went out; SUBJECT is the email's subject line. It proves what was sent, to whom and when, and stops two staff members from emailing the same client twice." },
          { id: "6.13-c", title: "Read the table: No emails sent yet", body: "The table reads No emails sent yet. A newer SENT date is better when checking whether a client was already contacted; an empty table is not a fault, it only means no email has been sent from here yet. On the live page the table reads No emails sent yet, so no client email has gone out from this page. Search the table for the client before composing a new email." },
          { id: "6.13-d", title: "Click Compose email at the top right to write a new email", body: "Click Compose email at the top right to write a new email. Use it when a client needs a message that has not been sent before." },
        ],
      },
      {
        id: "6.14",
        number: "6.14",
        title: "Archived tools",
        steps: [
          { id: "6.14-a", title: "Click Show archived tools (2) in the left panel", body: "Archived tools are the older tools, kept for historical reference. Archived means discontinued: they are not for daily work, only for looking up past work. Show archived tools (2) reveals two more cards, 05 Valuation and 06 Paperwork, taking the page from 4 tools to 6. Older valuations and paperwork still live there, so staff can open them when a client asks about an old month. Click Show archived tools only when looking for something old." },
          { id: "6.14-b", title: "Read the page now: 6 tools", body: "The page now shows 6 tools: 01 Form filling, 02 Calculators, 03 Download content, 04 Sent emails, 05 Valuation, 06 Paperwork. Archived tools are for reference only, and daily work uses the four current tools." },
          { id: "6.14-c", title: "Click the 05 Valuation card to open the archived Valuation tool", body: "Click the 05 Valuation card to open the archived Valuation tool. This opens the old monthly valuation tool, covered in section 6.15." },
        ],
      },
      {
        id: "6.15",
        number: "6.15",
        title: "Archived Valuation",
        steps: [
          { id: "6.15-a", title: "The Monthly valuation page opens on the Valuations tab", body: "Archived Valuation is the old monthly valuation tool. It shows, per client and month, whether the data providers sent their data and whether the figures were reconciled." },
          { id: "6.15-b", title: "Pick a Reporting month from the date picker", body: "Pick a Reporting month from the date picker to choose which month's valuations to see." },
          { id: "6.15-c", title: "Read the table columns", body: "The table columns are CLIENT, MONTH, PROVIDERS RECEIVED, BATCH, RECONCILIATION, REPORT, with an Open button on each row. Providers are the data sources, ProAffluence and FundsIndia. Reconciliation means matching the provider's figures with Fund Horizon's own records. Blocking warnings are problems that stop the report from being generated. Before a monthly report can go out, the data must arrive and match; this table shows where each client stands. Reconciled is better than processed or draft, because it means the figures matched; 0 blocking warnings is better than any number above 0, because each blocking warning stops the report." },
          { id: "6.15-d", title: "Read the table rows: six rows shown", body: "The table shows six rows: Aditya Satish Parchure, November 2026; Demo, November 2026; Demo, October 2026; Shivanand Narsing Gulvady, October 2026; Debabrata Mukherjee, October 2026; Aditya Satish Parchure, October 2026. The row for Aditya Satish Parchure, November 2026, reads ProAffluence, approved, warnings v1, so its data arrived and its report could be generated; the Demo row for November 2026 reads reconciled, 1 blocking, Not generated, so its one blocking warning stopped the report. Pick the Reporting month, find the client row, and clear any blocking warnings before generating." },
          { id: "6.15-e", title: "Read the Historical reports tab beside Valuations", body: "The Historical reports tab sits beside Valuations. It asks for a client before it shows a report." },
        ],
      },
      {
        id: "6.16",
        number: "6.16",
        title: "Archived Paperwork",
        steps: [
          { id: "6.16-a", title: "On the Operations page, open the 06 Paperwork card", body: "Archived Paperwork is the old paperwork tool. Staff staged files here, then parsed them together into buckets. It is archived, so Client report 2.0 is the current flow." },
          { id: "6.16-b", title: "Note the ARCHIVED badge on the Paperwork Processing page", body: "The Paperwork Processing page carries the ARCHIVED badge. Archived means discontinued: use Client report 2.0 for current work." },
          { id: "6.16-c", title: "Pick a client household in the CLIENT / HOUSEHOLD box", body: "Pick a client household in the CLIENT / HOUSEHOLD box. Pick the client household first, because changing the client later clears the draft." },
          { id: "6.16-d", title: "Click Add files to stage and pick the files", body: "Click Add files to stage and pick the files. Staging means collecting files before reading them; parsing means reading the files to extract the holdings; buckets are the groups the holdings are sorted into. Statements come from many providers, and parsing them together gives one combined view instead of many separate ones. OCR is Optical Character Recognition, reading text from scanned images." },
          { id: "6.16-e", title: "Note: Parse, Clear and Start from last month stay greyed out until files are staged", body: "Parse staged files (0), Clear staged files and Start from last month's report stay greyed out until files are staged. More staged files is better only up to the point that they belong to the same client; the count in Parse staged files (0) is 0 until files are added, and the button stays greyed out until then, which stops an empty parse." },
          { id: "6.16-f", title: "Start with empty buckets starts a blank draft", body: "Start with empty buckets starts a blank draft. Use it when the paperwork starts from scratch instead of from last month's report." },
        ],
      },
    ],
  },
  {
    id: "p7",
    number: 7,
    title: "Risk Profiling",
    dtpPage: 169,
    href: "https://fundhorizon.website/backoffice/risk-profiling",
    intro: "Risk profiling finds how much risk a client can take, and what mix of investments suits them. The page is a two-step planner: Step 1 picks an investing style, and the client can be sent the same planner on a link. Getting the mix right matters, because a client in the wrong mix panics and sells when markets fall; the right mix keeps them invested. The Risk Profiling page has no tabs. It is one screen, Step 1 of 2, with a progress bar about half full. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "7.1",
        number: "7.1",
        title: "Risk Profiling: one screen",
        steps: [
          { id: "7.1-1", title: "Open the Risk Profiling page", body: "Open https://fundhorizon.website/backoffice/risk-profiling. The page opens at Step 1 of 2. The Back to backoffice button at the top left returns to the backoffice. Step 1 of 2 means this is the first of two steps in the planner, and the progress bar about half full shows the same thing. Staff know there is a second step to come, so they do not treat this screen as the finished plan. Read this screen first, then use the Send to client panel or pick a style below." },
          { id: "7.1-2", title: "Type the Client name in the Send to client panel", body: "To send the planner to a client, type the Client name in the Send to client panel. Client name is required. The panel reads: A fresh link for each client. They get this same planner and nothing else; their details and plan are saved to your CRM as a lead with a follow-up. The Send to client panel makes a personal link that sends this same planner to a client. The client's answers come back saved to the CRM as a lead with a follow-up, so staff can call them. A lead is a prospective client record in the CRM, the client relationship manager. A fresh link for each client means every client gets their own link, so their answers are saved against them and not mixed with another client's. The client answers on their own device, in their own time, and staff still get the result without retyping it. Type the client's name exactly as it should appear in the CRM." },
          { id: "7.1-3", title: "Type the Mobile number (optional)", body: "Type the Mobile number. It is optional. The client's mobile number, only if staff want to reach the client on mobile. It is optional because the planner works without it; the link can go by email instead. Leave it blank if the client prefers email." },
          { id: "7.1-4", title: "Type the Email address (optional)", body: "Type the Email address. It is optional. The client's email address, only if the link is to be sent by email. It is optional because the link can also be shared another way, for example on a call or a message. Type the email the client actually reads." },
          { id: "7.1-5", title: "Click Create link", body: "Create link generates the client's personal link to this planner. Each client gets a fresh link, so their details and plan are saved to the CRM as their own lead with a follow-up. Click it once the client name is typed, then share the link with the client." },
          { id: "7.1-6", title: "Read the three investing styles and pick one: Conservative", body: "Read the three investing styles under How do you want your money to grow? Pick one style. No forms, no jargon - and you can change it anytime. Conservative: Grows steadily. Falls very little. Equity 15%, Debt 65%, Gold 5%, Liquid 15%. Fits if you need the money in 1-3 years, or market falls worry you. About 8% a year, assumed return. Low risk. Equity means shares, which grow the most but swing the most. Debt means bonds and fixed income, which pay steady interest. Gold is the metal, held as a hedge. Liquid means cash or near-cash, money available at once. The four numbers add to 100%, because they are shares of the whole portfolio. The assumed return is about 8% a year. Assumed means it is an assumption used for planning, not a promise. Low risk means the value falls very little. This style fits money needed in 1 to 3 years, or a client who worries when markets fall. A lower equity share is better here, because less equity means smaller falls; a higher assumed return is not better on its own, because it comes with more risk. On Rs 10,00,000, Conservative puts Rs 1,50,000 in equity, Rs 6,50,000 in debt, Rs 50,000 in gold and Rs 1,50,000 in liquid. At the assumed 8% a year, Rs 10,00,000 would grow to about Rs 10,80,000 in a year if the assumption holds. Pick Conservative when the goal is near or the client cannot bear a fall." },
          { id: "7.1-7", title: "Moderate: Balance of growth and safety", body: "Moderate: Balance of growth and safety. Equity 50%, Debt 33%, Gold 10%, Liquid 7%. Fits if goals are 3-7 years away, and you want growth without big shocks. About 10.5% a year, assumed return. Medium risk. Moderate splits the money about half and half between growth and safety, 50% equity and 33% debt, with 10% gold and 7% liquid. The assumed return is about 10.5% a year, higher than Conservative, because more equity means more growth, and more risk. It fits goals 3 to 7 years away, where there is time to ride out a fall but not enough time for an aggressive mix. More equity is better only when the goal is far enough away; for a 3-year goal, 50% equity is the middle ground, not the safe end. On Rs 10,00,000, Moderate puts Rs 5,00,000 in equity, Rs 3,30,000 in debt, Rs 1,00,000 in gold and Rs 70,000 in liquid. At the assumed 10.5% a year, Rs 10,00,000 would grow to about Rs 11,05,000 in a year if the assumption holds, which is Rs 25,000 more than Conservative's Rs 10,80,000, and that extra return is the reward for taking medium risk instead of low risk. Pick Moderate for a mid-term goal where the client wants growth but not big shocks." },
          { id: "7.1-8", title: "Aggressive: Maximum long-term growth. Big ups and downs", body: "Aggressive: Maximum long-term growth. Big ups and downs. Equity 85%, Debt 7%, Gold 6%, Liquid 2%. Fits if goals are 7+ years away, and you can stay calm when markets fall. About 12% a year, assumed return. High risk. Aggressive puts 85% in equity, so it grows the most over a long time and falls the most in a bad year. The assumed return is about 12% a year, the highest of the three, because equity carries the highest expected return and the highest risk. It fits goals 7 or more years away, where there is time to recover from a fall. A higher assumed return is better only when the client can stay calm through big falls; for a goal under 7 years, 85% equity is worse, because a fall near the goal leaves no time to recover. On Rs 10,00,000, Aggressive puts Rs 8,50,000 in equity, Rs 70,000 in debt, Rs 60,000 in gold and Rs 20,000 in liquid. At the assumed 12% a year, Rs 10,00,000 would grow to about Rs 11,20,000 in a year if the assumption holds, Rs 40,000 more than Moderate's Rs 11,05,000 and Rs 1,20,000 more than Conservative's Rs 10,80,000, and that extra return is the reward for taking high risk. Pick Aggressive only for a long-term goal with a client who will not panic and sell in a fall." },
          { id: "7.1-9", title: "Click Not sure? Answer 3 quick questions", body: "Click Not sure? Answer 3 quick questions if you are not sure which style fits. Three quick questions help pick a style for a client who cannot choose. Guessing a style is worse than answering three questions, because a wrong style means the wrong mix and a client who sells in panic. Use it whenever the client hesitates between styles, and let the answers decide." },
        ],
      },
    ],
  },
  {
    id: "p8",
    number: 8,
    title: "Academy",
    dtpPage: 175,
    href: "https://fundhorizon.website/backoffice/learn",
    intro: "FH Academy is the backoffice learning area. It holds the new joiner process note, the module library, the taxation guide, the leaderboard and the glossary. The page heading reads FH Academy. XP means experience points, points earned for finishing lessons; they track how much a staff member has learned. A streak is the number of days in a row of learning. Level 1 Trainee is the starting level. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "8.1",
        number: "8.1",
        title: "Open the Academy",
        steps: [
          { id: "8.1-a", title: "Click ACADEMY in the top navigation bar", body: "The ACADEMY tab opens the learning area. All training lives in one place, so staff do not learn from scattered documents. Click the tab whenever starting a lesson or looking up a guide." },
          { id: "8.1-b", title: "The FH Academy home opens: click Start Lesson 1", body: "Start Lesson 1 begins the first lesson, MF Distributor, Lesson 1. Lessons run in order, so starting at Lesson 1 builds the basics before the harder modules. Click it on the first visit, and after that pick up from the next lesson shown." },
          { id: "8.1-c", title: "Read the four cards: click Open Process Note in the New Joiner Guide card", body: "The home page shows four cards. The Process Note is the new joiner SOP, a Standard Operating Procedure, the written guide to how the firm works. A new joiner reads it instead of asking every question, and it sets the same standard for everyone. Open it on day one and work through it in order." },
          { id: "8.1-d", title: "Click Explore Modules (19) in the Modules and Certification card", body: "Explore Modules (19) shows the 19 modules. Scroll down the Home page to see the five learning tracks and Your stats. The tracks are Distributor essentials (0/54 lessons), Investor foundations (0/69), Plan and invest (0/86), Review and retain (0/48) and NISM exam prep (0/86). Your stats read Level 1 Trainee, 0 XP, 283 XP to level 2, Cards due today 20. The 19 modules are grouped into five tracks. A track is a set of modules for one purpose: Distributor essentials teaches what a distributor does; Investor foundations teaches the basics for clients; Plan and invest teaches goal-based investing; Review and retain teaches rebalancing and withdrawals; NISM exam prep teaches for the NISM exams. NISM is the National Institute of Securities Markets, which runs the exams a distributor must pass. The counts are progress: 0/54 lessons means 0 of 54 lessons are done. XP is experience points earned for finishing lessons. Cards due today are flashcards due for revision. A higher first number is better, because it means more lessons done; 0/54 is the starting point, and 54/54 means the track is finished. Your stats read 0 XP and 283 XP to level 2, so 283 more points are needed to reach level 2; Cards due today 20 means 20 flashcards are waiting for revision today. Pick the track for the reader's role and work through its modules in order." },
          { id: "8.1-e", title: "Click Open Taxation Guide in the Taxation Reference card", body: "The Taxation guide is the reference for how PMS, mutual funds, equity and F&O are taxed. F&O is Futures and Options, exchange-traded contracts. Tax rules change every year, and the guide is the reference staff check before advising a client. Open it before answering a tax question, and check the rules year on the page." },
          { id: "8.1-f", title: "Click Open Varsity Library in the Zerodha Varsity card", body: "Zerodha Varsity is Zerodha's free investor education library; Fund Horizon keeps a focus set of its chapters inside the Academy. When a module only covers the basics, Varsity gives the deeper reading. Open it for background reading on a topic the module did not cover in full." },
          { id: "8.1-g", title: "Read the Did You Know fact, then click Next Fact", body: "Did You Know shows one short fact at a time, and Quick Check asks one quiz question about it. The Quick Check question sits below the fact. The fact on screen is about exit load, the fee charged when units are sold soon after buying. One fact a day plus one question keeps knowledge fresh without a long lesson. Answering the Quick Check correctly is better than skipping it, because it proves the fact was understood. Read the fact, answer the Quick Check, then click Next Fact for the next one." },
        ],
      },
      {
        id: "8.2",
        number: "8.2",
        title: "Process Note",
        steps: [
          { id: "8.2-a", title: "Click Process Note in the Academy tab row", body: "The Process Note tab opens the note. It is the single document that tells a new joiner what the firm does and how, so the first week has a plan instead of guesswork. Click the tab on day one." },
          { id: "8.2-b", title: "Read the note: Fund Horizon - New Joiner Process Note, Nov 24 2026", body: "The note opens: Fund Horizon - New Joiner Process Note, Nov 24 2026, Internal SOP and Onboarding. It has 10 sections: 1 What is FH?, 2 Work at a Glance, 3 Research, 4 Forms, 5 Monthly Valuation, 6 Portfolio Review, 7 CRM, 8 Recurring Tasks, 9 Golden Rules, 10 Suggested First Week. Click a numbered shortcut to jump to that section. Monthly Valuation is an 8-step checklist. Suggested First Week runs Day 1 to Day 5, with a Print this checklist button and Mark Day as complete checkboxes. SOP means Standard Operating Procedure, the firm's written way of working. The 10 sections cover the whole job, from what the firm is to the first week's plan. Monthly Valuation is the monthly client valuation routine, written as an 8-step checklist so no step is missed. A checklist beats memory; ticking each step proves the valuation was done fully. More days marked complete is better, because Day 1 to Day 5 is the first-week plan, and an unmarked day means that day's work is still open. Follow Suggested First Week day by day, tick Mark Day as complete at the end of each day, and print the checklist if a paper copy is needed." },
        ],
      },
      {
        id: "8.3",
        number: "8.3",
        title: "Varsity",
        steps: [
          { id: "8.3-a", title: "Click Varsity in the Academy tab row", body: "The Varsity tab opens the library. It holds the full chapters for background reading, where a module only gives the summary. Click the tab when a topic needs more depth." },
          { id: "8.3-b", title: "Type in Search across all modules and chapters to find a chapter", body: "The library holds 125 listed chapters across 8 integrated modules. The search box searches all 125 chapters at once. Searching by name is faster than opening each module. Fewer results after a search is better, because it means the search narrowed to the right chapter; 125 results means no search was typed yet. Type the chapter name or a keyword from it." },
          { id: "8.3-c", title: "Read the mindmap and click a module node to open it", body: "The mindmap is the headline view. Click a module node to open it. The eight integrated modules are Introduction to Stock Markets (15 chapters), Personal Finance - Mutual Funds (33), Personal Finance - Insurance (9), NPS: National Pension System (9), Fundamental Analysis (16), Sector Analysis (17), Integrated Financial Modelling (18) and Markets and Taxation (8). A mindmap is a visual map of the modules; each node is one module, and the number beside it is its chapter count. Fundamental Analysis means judging a company by its business and numbers. NPS is the National Pension System, the government retirement scheme. The map shows the whole library at a glance, so a reader picks the module that matches the question instead of guessing. The chapter counts are not a ranking; 33 chapters in Mutual Funds only means it is the biggest module, because mutual funds are the firm's main product. The eight counts add to 125, 15 + 33 + 9 + 9 + 16 + 17 + 18 + 8 = 125, so the map covers the whole focus set. Click the node for the module the reader needs." },
          { id: "8.3-d", title: "Scroll to Show modules coming later for modules not yet integrated", body: "Each row links out to Zerodha. These are Varsity modules that are not yet inside the Academy, so each row opens on Zerodha's own site. The full Varsity library is bigger than the 125-chapter focus set, and these modules are still worth reading. Click a row to read that module on Zerodha." },
        ],
      },
      {
        id: "8.4",
        number: "8.4",
        title: "Taxation",
        steps: [
          { id: "8.4-a", title: "Click Taxation in the Academy tab row", body: "The page is the Taxation guide - PMS, mutual funds, equity and F&O, FY 2026-27 Rules, checked 28 October 2026. It reads: General education only - this is not tax advice. The guide explains the tax on each product for the 2026-27 financial year, and the checked 28 October 2026 date shows when the rules were last verified. FY means Financial Year, April to March. Tax rules change every year, so staff must check the rules year before advising a client. General education only means the page teaches the rules; it is not personal tax advice for a client. Open the guide before answering a tax question, and never present it as advice for one client's own tax." },
          { id: "8.4-b", title: "Pick a product on the Decision map: click Equity - listed shares", body: "The Decision map is a set of buttons, one per product, and each button opens that product's tax path. Listed shares are shares bought on a stock exchange. Each product is taxed differently, so the map routes the reader to the right rules instead of showing all of them at once. Click the button for the product the client holds." },
          { id: "8.4-c", title: "Read the path chips: STCG 20%, LTCG 12.5% above Rs 1.25 lakh a year", body: "Read the path chips: Listed shares up to 12 months short-term, over 12 months long-term, STCG 20%, LTCG 12.5% above Rs 1.25 lakh a year. STCG is Short-Term Capital Gains, the profit on shares sold within 12 months, taxed at 20%. LTCG is Long-Term Capital Gains, the profit on shares held over 12 months, taxed at 12.5% on gains above Rs 1.25 lakh a year. How long a client held the shares decides the tax rate, so the holding period is the first question to ask. The lower rate is better for the client, so holding over 12 months is better than selling early, where the rules allow. On a gain of Rs 1,00,000, short-term tax is 20% of Rs 1,00,000 = Rs 20,000. On a long-term gain above the Rs 1.25 lakh yearly limit, the tax is 12.5%, so on the same Rs 1,00,000 above the limit it is Rs 12,500, which is Rs 7,500 less. Check the holding period first, then read the rate that applies." },
          { id: "8.4-d", title: "Open one of the four guides: Equity, Mutual funds, PMS or F&O", body: "The page holds four guides: Equity, Mutual funds, PMS and F&O. Click Open the Equity - listed shares guide to open the Equity guide. Each guide covers one product's tax in full. Equity, mutual funds, PMS and F&O are taxed under different rules, so one combined page would mix them up. Open the guide for the product in question and read it before answering." },
        ],
      },
      {
        id: "8.5",
        number: "8.5",
        title: "Leaderboard",
        steps: [
          { id: "8.5-a", title: "Click Leaderboard in the Academy tab row", body: "The Leaderboard tab opens the XP ranking. The Leaderboard ranks staff by XP, the experience points earned for finishing lessons. It is the visible scoreboard for learning. A visible ranking shows who is learning and how much, which pushes the team to keep going. Click the tab to check the board." },
          { id: "8.5-b", title: "Switch between This week and All time", body: "The board reads No XP yet this period and You: not ranked yet. Tick Hide me from the leaderboard to hide yourself from the board. This week shows only this week's XP, and All time shows total XP. No XP yet this period means no lessons were finished in that period, and You: not ranked yet means the reader has earned no XP at all. The weekly board shows who is learning now, while the all-time board shows total progress. More XP is better, because it means more lessons finished; 0 XP is the starting point, not a fault. Use This week to see current effort, All time to see total progress, and tick Hide me from the leaderboard only if the reader does not want their name shown." },
        ],
      },
      {
        id: "8.6",
        number: "8.6",
        title: "Glossary",
        steps: [
          { id: "8.6-a", title: "Click Glossary in the Academy tab row", body: "The Glossary tab opens a dictionary panel on the right of the page. The Glossary is the plain-language dictionary of about 100 terms used across the backoffice. Every module uses short terms, and the glossary gives the full form and the plain meaning in one place. Click the tab whenever a term is unclear." },
          { id: "8.6-b", title: "Type in Search terms to find a term", body: "The Glossary dialog opens on the right. Type in Search terms to find a term. The glossary holds about 100 terms, including NAV, AUM, AMC, AMFI, SEBI, XIRR, CAGR, TER, ARN, EUIN, KYC, PMS, AIF, RTA, Demat, Folio, SIP, STP, SWP, ELSS, ULIP, PPF, NPS and EPF. NAV is Net Asset Value, the per-unit price of a fund. AUM is Assets Under Management, the total money a fund or firm manages. AMC is an Asset Management Company. AMFI is the Association of Mutual Funds in India. SEBI is the Securities and Exchange Board of India, the market regulator. XIRR is the Extended Internal Rate of Return, the annualised return counting cash-flow dates. CAGR is the Compound Annual Growth Rate, the steady yearly growth rate. TER is the Total Expense Ratio, the fund's yearly cost. ARN is the AMFI Registration Number, the distributor's licence number. EUIN is the Employee Unique Identification Number. KYC is Know Your Customer. PMS is Portfolio Management Service. AIF is an Alternative Investment Fund. RTA is a Registrar and Transfer Agent. Demat is a dematerialised account, which holds shares electronically. A folio is the account number with a fund. SIP is a Systematic Investment Plan, STP a Systematic Transfer Plan, SWP a Systematic Withdrawal Plan. ELSS is an Equity Linked Savings Scheme, a tax-saving fund. ULIP is a Unit Linked Insurance Plan. PPF is the Public Provident Fund, NPS the National Pension System, EPF the Employees' Provident Fund. Knowing the full form stops mistakes, because a term guessed wrong leads to the wrong advice. Type the term in Search terms and read its entry before using it with a client." },
        ],
      },
    ],
  },
];
