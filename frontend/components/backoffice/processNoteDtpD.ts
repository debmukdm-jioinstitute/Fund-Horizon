// Fund Horizon Process Note - web data draft.
// Source: "Fund Horizon - Backoffice - Desktop Procedure" (DTP), 237 pages,
// created by Debabrata Mukherjee, last revision 7 December 2026, Version 1.0.
// Every step below comes from the DTP text. Figures are quoted only where the
// DTP gives them. No market content (no Nifty hero, index tiles, Breadth,
// Flows, Biggest moves, Sectors today) and no password or credential appears.
// Simple English only; every label is explained on first use.

// Chunk D: phases 9 to 11 (Settings, CRM, HRMS) plus the New Joiner Process Note (DTP 8.2).
// Split from dtp-data.ts; ids, titles and bodies are copied exactly.
// Keep this file under 100KB so it fits one connector push.

import type { ProcessNotePhase } from "./processNoteDtp";

export const PROCESS_NOTE_PHASES_D: ProcessNotePhase[] = [
  {
    id: "p9",
    number: 9,
    title: "Settings",
    dtpPage: 191,
    href: "https://fundhorizon.website/backoffice/settings",
    intro: "Settings holds the backoffice controls: lead generation, staff and permissions, the AI control centre, FH Recommended picks, watchlists, the Claude connection and data health. The page opens on Lead generation. These controls decide who can sign in, which funds the firm marks as its picks, which AI models answer questions, and where the data comes from. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "9.1",
        number: "9.1",
        title: "Open Settings",
        steps: [
          { id: "9.1-a", title: "Click SETTINGS in the top navigation bar", body: "This opens the Settings area, where the backoffice controls live. You come here whenever you need to change how the backoffice works, rather than to look at client or fund data." },
          { id: "9.1-b", title: "Click the Settings pages dropdown to list the seven sub-pages", body: "The dropdown lists seven sub-pages: Lead generation, Staff and permissions, AI control centre, FH Recommended, Watchlists, Claude connection (MCP) and Data health. The dropdown is the way to move between the seven Settings pages, so you do not have to go back to the home page each time." },
        ],
      },
      {
        id: "9.2",
        number: "9.2",
        title: "Lead generation",
        steps: [
          { id: "9.2-a", title: "Read the Client intake panel and its QR code", body: "The Client intake panel shows a QR preview for the client intake page, https://fundhorizon.website/lead. A QR code is a square barcode that a phone camera reads to open a web page. The intake page is where a new client first gives their details, so the QR code is what you print on a card or show at an event. Click Download QR to save the code for printing, or Copy link to copy the address to share it in a message or email." },
          { id: "9.2-b", title: "Read the Crossword game panel and its QR code", body: "The Crossword game panel shows a QR preview for the crossword game, https://fundhorizon.website/crossword. The crossword is a lead magnet, a free game that brings new people to the firm and collects their interest. Click Download QR or Copy link to share it, or Play crossword to open the game and check it works." },
          { id: "9.2-c", title: "Click View CRM at the top right to open the CRM", body: "Click View CRM at the top right to open the CRM. Use this when a lead has come in and you want to go straight to the client records to follow it up." },
        ],
      },
      {
        id: "9.3",
        number: "9.3",
        title: "Staff and permissions",
        steps: [
          { id: "9.3-a", title: "Open Staff and permissions and read the staff table", body: "Open Staff and permissions from the dropdown. The page lists 3 staff members, all Administrator, All pages, Active: Admin (admin), Debabrata Mukherjee (debmuk.dm1@gmail.com) and admins (admins). Administrator is the highest role, and All pages means the person can open every backoffice page. Active means the account can sign in. This page controls who can sign in to the backoffice and what they can open. Only an Administrator can change staff, because these controls decide who sees client money data. Read this table when you need to check who has access, for example when someone leaves or joins. Three people with full Administrator access is a lot: every one of them can open every page and change staff, so keep this list short and take access away when someone leaves." },
          { id: "9.3-b", title: "Click + Add staff to add a staff member", body: "Click + Add staff to add a staff member. Use this when a new person joins the firm and needs a backoffice account of their own, so they do not share someone else's sign-in." },
          { id: "9.3-c", title: "Fill Step 1 Details in the Add staff dialog", body: "Step 1 Details asks for Full name, Email / username, Mobile (optional, 10-digit Indian mobile) and Password (optional; blank means a temporary password is generated). The dialog has three steps: Details, Access and Review. Details collects who the person is; Access decides which pages they can open; Review lets you check everything before you finish. A temporary password is one the system makes up and the new person changes on first sign-in, so you do not have to invent one for them." },
          { id: "9.3-d", title: "Click Manage beside a staff member", body: "Click Manage beside a staff member to open the Manage menu: View details, Edit access, Deactivate, Reset password and Delete record (disabled). Use this menu to change one person's access or to stop their account. View details shows the record, Edit access changes which pages they can open, Deactivate blocks the account from signing in, and Reset password gives them a new password when they are locked out. Delete record is switched off, so a staff record cannot be deleted from here." },
        ],
      },
      {
        id: "9.4",
        number: "9.4",
        title: "AI control centre",
        steps: [
          { id: "9.4-a", title: "Open AI control centre and read the Provider Registry", body: "Open AI control centre. The AI Models and Provider Registry panel (Live v8) lists 6 providers with their status, chain roles, last latency and success, and a Test button each. This page controls the AI models that write the plan explainers and answer Ask AI questions. A chain tries providers in order until one answers, so the backoffice keeps working even when one provider fails. A provider is a company that supplies an AI model. Latency is how long the model takes to answer, and the Test button checks whether that provider is working. Read this panel when an AI answer is slow or missing, to see which provider is at fault. Ready is the good state: the provider is working. Needs Key is the bad state: the provider cannot run at all until its key is added. For example, groq is the Primary for explain, so it is tried first on every explainer; if it fails, deepseek, the Fallback 1, answers instead." },
          { id: "9.4-b", title: "Read the six providers and their chain roles", body: "The six providers are groq (explain Primary), deepseek (explain Fallback 1, ask_ai Fallback 1), gemini (explain Fallback 2), openrouter (explain Fallback 3), groq-large (explain Fallback 4, ask_ai Primary) and ollama (explain Fallback 5). gemini and openrouter read Needs Key. Primary is the provider tried first, and a Fallback is the next one tried if the first one fails or gives a stale or empty answer. Needs Key means the provider cannot run yet because its API key, the secret code that unlocks it, has not been added. If you see Needs Key, that provider is skipped and the chain moves on." },
          { id: "9.4-c", title: "Scroll to Execution Chains and Fallbacks", body: "The EXPLAIN chain runs PRIMARY groq, then FALLBACK 1 deepseek, 2 gemini, 3 openrouter, 4 groq-large and 5 ollama. The ask_ai chain runs PRIMARY groq-large, then FALLBACK 1 deepseek. A chain is the order in which providers are tried. EXPLAIN writes the plan explainers, and ask_ai answers the Ask AI questions. If one provider gives a stale or empty answer, the chain moves to the next one, so the reader still gets an answer. You change the order here when a provider becomes slow or unreliable." },
          { id: "9.4-d", title: "Read the Runtime Parameters", body: "Runtime Parameters read Timeout 15000 ms, Max retries 0, Failure cooldown 30000 ms and Cache TTL 600000 ms. These are the safety limits for AI calls. Timeout is how long to wait for an answer: 15,000 ms is 15 seconds, after which the call is treated as failed. Max retries is how many times to try the same provider again: 0 means no retry, the chain moves on at once. Failure cooldown is how long a failed provider is rested: 30,000 ms is 30 seconds. Cache TTL is how long an answer is kept and reused: 600,000 ms is 10 minutes, so the same question is not asked to the provider twice in ten minutes. These limits keep the backoffice fast and stop a slow provider from holding up the page. A longer Timeout waits longer for a slow answer but holds the page up; a shorter one fails fast and moves to the next provider. A longer Cache TTL reuses answers more and asks the provider less, but the answers can go stale; 10 minutes is the balance the firm uses. Max retries 0 means no second chance for the same provider, which is faster than retrying one that has already failed." },
        ],
      },
      {
        id: "9.5",
        number: "9.5",
        title: "FH Recommended",
        steps: [
          { id: "9.5-a", title: "Open FH Recommended and click Mutual Funds (31)", body: "Open FH Recommended. Click Mutual Funds (31) to see the 31 funds. The number in brackets is how many funds are on the marked-picks list, so you can see at a glance how long the list is. This page holds the list of mutual funds and PMS strategies the firm has marked as FH Recommended picks. You add a fund or a strategy here, and you remove one here. The list is the firm's own marked picks, so change it only when the firm decides a pick has changed. A longer list is not better or worse by itself; what matters is that every fund on it is one the firm still stands behind." },
          { id: "9.5-b", title: "Read the funds table: Code, Fund Name, Action", body: "The table lists Code, Fund Name and Action, with a red Remove link per row. The first rows shown are 100349 ICICI Prudential Large and Mid Cap Fund, 101262 Nippon India Power and Infra Fund, 101635 DSP Large Cap Fund, 102352 HSBC Flexi Cap Fund, 100144 Invesco India Large and Mid Cap Fund, 106823 ICICI Prudential Small Cap Fund and 108202 DSP Natural Resources And New Energy Fund. Code is the AMFI scheme code, the number that identifies a mutual fund scheme, and it is what links the row to the right fund. Remove takes the fund off the marked-picks list, so it no longer shows as a marked pick. Use Remove when the firm stops recommending a fund." },
          { id: "9.5-c", title: "To add a fund, type the AMFI Scheme Code and Fund / Scheme Name", body: "To add a fund, type the AMFI Scheme Code and the Fund / Scheme Name, then click + Add Recommended. The code must match the fund, so the list stays correct: a wrong code would mark the wrong fund. Check the code against the AMFI list before you add it." },
          { id: "9.5-d", title: "Click PMS Strategies (9) to see the 9 strategies", body: "Click PMS Strategies (9) to see the 9 strategies. The number in brackets is how many PMS strategies are on the marked-picks list." },
          { id: "9.5-e", title: "Read the strategies table: APMI ID, Strategy Name, Action", body: "The strategies table lists APMI ID, Strategy Name and Action, with a red Remove link per row. The rows shown are 174 Stallion Asset Core Fund, 324 Sundaram SISOP, 325 Sundaram S.E.L.F, 327 Sundaram Rising Star, 606 Buoyant Opportunities PMS, 731 360 ONE Multicap PMS and 781 ICICI Prudential PMS Value Strategy. APMI ID is the number that identifies a PMS strategy, given by APMI, the association for portfolio managers. Remove takes the strategy off the marked-picks list. Use it when the firm stops recommending that strategy." },
        ],
      },
      {
        id: "9.6",
        number: "9.6",
        title: "Watchlists",
        steps: [
          { id: "9.6-a", title: "Open Watchlists: No watchlists configured", body: "Open Watchlists. The Watchlist Items (0) panel reads: No watchlists configured. Add an item above to track. A watchlist is a short list of funds or other items the firm wants to follow together. Nothing is being watched yet, so the page starts empty. The 0 means nothing is being watched yet. This is an empty page, not a broken one: it is waiting for the first item to be added. 0 is not a bad number here; it only means the firm has not started watching anything yet." },
          { id: "9.6-b", title: "To add an item, type the Watchlist Group, Item Type and Identifier", body: "To add an item, type the Watchlist Group, pick the Item Type (Mutual Fund Scheme), type the Identifier, then click + Add. A Watchlist Group is a name for a set of items you want to follow together, for example funds for one client. Item Type says what kind of item it is, and the Identifier is the code of the fund or item, for example a scheme code. Add the group name first, so items for different purposes stay apart." },
        ],
      },
      {
        id: "9.7",
        number: "9.7",
        title: "Claude connection (MCP)",
        steps: [
          { id: "9.7-a", title: "Open Claude connection (MCP)", body: "Open Claude connection (MCP). The page holds three panels: Claude Desktop, Claude on phone and the web, and Claude Code. MCP, the Model Context Protocol, is the link that lets Claude, the AI assistant, read Fund Horizon data and act on it. This page sets up that link on desktop, on phone and web, and in Claude Code. Each panel is one way to connect Claude to Fund Horizon, so pick the one that matches where you use Claude." },
          { id: "9.7-b", title: "Claude Desktop: download, open and install the .mcpb file", body: "Claude Desktop: 1 Click Download Fund Horizon for Claude. 2 Open the downloaded file Fund-Horizon-for-Claude.mcpb (double-click it). 3 Click Install. The file is made just for you and already contains your sign-in. Do not share it. The .mcpb file is a one-click installer that sets up the connection and signs you in, so anyone who gets the file could use your sign-in. Keep it on your own computer only." },
          { id: "9.7-c", title: "Claude on phone and the web: add a custom connector", body: "Claude on phone and the web: 1 Click Copy the Fund Horizon address. 2 On claude.ai open Settings, Connectors, Add custom connector, Name it Fund Horizon, paste the address, click Add. 3 Click Connect, sign in and allow. This needs a Claude Pro, Max, Team or Enterprise plan. A custom connector is a link you add yourself inside Claude, and the paid plan is needed because the free plan does not allow custom connectors. Use this when you work in Claude on your phone or in the browser." },
          { id: "9.7-d", title: "Claude Code: copy the connect command into your terminal", body: "Claude Code: Click Copy the connect command, then paste it into your terminal. A terminal is the text window where you type commands on your computer. This sets up Claude Code, the version of Claude that works in the terminal, to reach Fund Horizon. Use it when you work in Claude Code rather than the Claude app." },
          { id: "9.7-e", title: "Scroll down to My connections (10) and read the table", body: "Scroll down to My connections (10) to see the connected Claude apps, with Name, Account, Created, Expires, Last used and Remove. The first row reads Claude (web and mobile), Admin (admin), created 07 Dec 2026, expires 08 Dec 2026, last used 07 Dec 2026. This table is the record of every Claude app linked to the backoffice. Created is when the link was made, Expires is when it stops working, and Remove breaks the link. Check this table when a Claude link stops working, and remove links you no longer use, because each one holds your sign-in. For example, the Claude (web and mobile) link made on 07 Dec 2026 expires on 08 Dec 2026, so it lasts one day and must be remade; the Claude Desktop link made on 06 Nov 2026 runs to 04 Feb 2027, about three months. A shorter expiry is safer but needs remaking sooner." },
        ],
      },
      {
        id: "9.8",
        number: "9.8",
        title: "Data health",
        steps: [
          { id: "9.8-a", title: "Open Data health and read the heading", body: "Open Data health at https://fundhorizon.website/backoffice/data-health. The heading reads Data Health and Upstream Source Registry. The Refresh Diagnostics button sits at the top right. Data health shows where every number in the backoffice comes from and whether each source is up to date. If a figure looks wrong, check here first, before you trust it or quote it to a client. Upstream means the outside sources the data comes from, such as AMFI and NSE. Refresh Diagnostics runs the checks again and updates the statuses, so use it when you want a fresh reading rather than the last check." },
          { id: "9.8-b", title: "Read the Source Adapters Registry: 16 adapters", body: "The Source Adapters Registry lists 16 adapters with Status, Frequency, Last Success and a Sync button per row: AMFI India NAV, AMFI Total Expense Ratios, APMI PMS Performance, Advisorkhoj Public Research, Cboe Historical Volatility, Corporate Fundamentals and Filings, ECB Reference FX, FH Score and Recommendation Snapshots, Federal Reserve Economic Data, Fund Horizon Screening Engine, India G-Sec Yields (scraped), MFapi Scheme History, NSE Indices, Derivatives and Flows, Official Factsheets, Open RSS News Feeds and US Treasury Par Yield Curve. An adapter is one data source, for example AMFI India NAV, which is the daily net asset values from AMFI. Status says whether the source is working: Ready means it is working, pending means it has not finished, and Needs Key means it needs a secret key before it can run. Frequency says how often it updates, Last Success says when it last updated, and Sync pulls the latest data now. Use Sync when a source looks out of date and you need fresh numbers. Ready is the good state and Needs Key is the bad one: a source that Needs Key gives no data at all. Fresher is better. For example, AMFI India NAV last succeeded on 7 Dec 2026 at 12:02, the same day, so its NAVs are current; Advisorkhoj Public Research reads pending with no last success, so it has not delivered anything yet. Intraday is fresher than Daily: NSE Indices, Derivatives and Flows updates through the day, while AMFI India NAV updates once a day." },
        ],
      },
    ],
  },
  {
    id: "p10",
    number: 10,
    title: "CRM",
    dtpPage: 216,
    href: "https://fundhorizon.website/backoffice/crm",
    intro: "CRM is short for Client relationship manager. The page holds households, contacts, leads, opportunities, tasks and deadlines for the firm's clients. The CRM is where the firm keeps its client work. Every family, person, enquiry, sale, task and deadline lives here, so a relationship manager can see the whole client picture in one place. On 7 December 2026 the workspace held no records at all: 0 households, 0 contacts, 0 leads, 0 opportunities, Rs 0 pipeline, 0 tasks and 0 deadlines. Every list reads Nothing matches these filters. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "10.1",
        number: "10.1",
        title: "Open CRM and read the home page",
        steps: [
          { id: "10.1-1", title: "Type in the Universal search box Search everything...", body: "Click CRM in the top navigation. The page opens with the heading Client relationship manager and the breadcrumb RESEARCH / CRM. The home page is the starting point of the CRM. It searches everything and shows the four headline numbers and the six areas of the CRM. Type in the Universal search box Search everything... Pick a scope first if you want to narrow the search: All, Mutual funds, Fund managers, PMS funds, AMCs, CRM records, News and notes, Markets, Official forms or Modules. All is the scope when the page opens. Click Search. Universal search searches the whole backoffice, not just the CRM. The scope narrows the search to one kind of record, so the results stay short. Use it when you need to find a client, a fund or a record fast, instead of opening each tab." },
          { id: "10.1-2", title: "Read the four CRM overview cards", body: "WON THIS MONTH 0, Rs 0. OVERDUE TASKS 0, open, due before today. POLICY RENEWALS 0, next 30 days. OPEN PIPELINE Rs 0, 0 opportunities. Below them, AUM by household tier reads No data yet, with Platinum (0), Gold (0), Silver (0) and Standard (0), each 0 and Rs 0. These four cards are the headline numbers of the CRM: money won this month, tasks that are late, policies coming up for renewal, and the value of open sales. AUM is short for Assets Under Management, the total money the firm looks after, and the tiers group families by how much money they hold, from Platinum at the top to Standard. Higher is better for WON THIS MONTH and OPEN PIPELINE, because more money won and more possible sales mean a healthier business; lower is better for OVERDUE TASKS, because 0 means nothing is late. POLICY RENEWALS is neither good nor bad by itself: a higher number only means more follow-up work is due. They are all zero because the workspace holds no records yet. When records arrive, these cards tell a manager where the money and the overdue work are, at a glance. For example, if one household held Rs 50 lakh and another held Rs 5 lakh, the first would sit in a higher tier than the second, and the AUM by household tier panel would show that split." },
          { id: "10.1-3", title: "Read the six numbered cards", body: "Card 01 Households has a blue Open Households button. The six cards are the six areas of the CRM: Households, Contacts, Leads, Opportunities, Tasks and Deadlines. Each card is a link to its tab, so this page is also the map of the CRM: start here and click the area you need." },
          { id: "10.1-4", title: "Read cards 02 to 06: Contacts, Leads, Opportunities, Tasks, Deadlines", body: "Cards 02 Contacts, 03 Leads, 04 Opportunities, 05 Tasks and 06 Deadlines each show only a number, a title and an arrow. Click a card to open its tab. The arrow means the card is a link. These cards carry no description text, so read the section for that area in this chapter to know what it holds." },
        ],
      },
      {
        id: "10.2",
        number: "10.2",
        title: "Households",
        steps: [
          { id: "10.2-1", title: "Click the Households tab", body: "The list opens with 0 records. A household is one family or client group, and this tab lists them all, so you can find any family and open its record. All the people, money and work for that family sit under its household, so the firm deals with the family as one unit instead of as separate people." },
          { id: "10.2-2", title: "Click New household at the top right", body: "Use this when a new family becomes a client and needs a household record, so all their people, money and work sit under one name." },
          { id: "10.2-3", title: "Type the Household name and Notes, then click Create household", body: "Type the Household name, for example Sharma family, and Notes if needed. Notes is optional. Create household adds the household. Close leaves the form without adding anything. The household name is usually the family name. Notes hold background such as the relationship and preferences, so the next person who opens the record understands the family. Create household saves the record; Close drops what you typed and adds nothing." },
          { id: "10.2-4", title: "Read the list: Household, Owner, AUM, Tier, Direct plan, Open opps, Created", body: "Use Search households... to find a household, and Owner: all and Tier: all to narrow the list. With no records the list reads Nothing matches these filters. and 0 records. Owner is the staff member who looks after the household, AUM is the money it holds, Tier is its size band, Direct plan says whether it uses direct plans, Open opps is how many open sales it has, and Created is when the record was made. Higher AUM and a higher tier mean a bigger client, and more open opportunities mean more possible sales, but a household with no open sales is not a bad client, it only means nothing is being sold to them right now. The filters narrow the list when it grows long, so you can find one family fast. For example, picking Tier Platinum would show only the biggest families." },
        ],
      },
      {
        id: "10.3",
        number: "10.3",
        title: "Contacts",
        steps: [
          { id: "10.3-1", title: "Click the Contacts tab", body: "The list opens with 0 records. Contacts are the people inside the households. A contact is one person. Each contact belongs to a household and has a relation to the family, such as spouse or child, so the firm knows who it is dealing with in each family. This tab lists them all, so you can find any person and see which family they belong to." },
          { id: "10.3-2", title: "Click + New contact at the top right", body: "Use this when a new person joins a household, for example a spouse or a child, so their details are recorded under the right family." },
          { id: "10.3-3", title: "Pick the Household and Relation, type the Name, then click Add contact", body: "Pick the Household, pick the Relation (self, spouse, child, parent, sibling, dependent or other), then type the Name. Mobile and Email are optional. Add contact adds the contact. Cancel leaves the form without adding anything. Household links the person to their family, and Relation says how they are related, which matters for joint decisions and for who can be contacted about the family's money. Mobile and Email are optional, so you can add a person even before you have their number or email." },
          { id: "10.3-4", title: "Read the list: Name, Email, Mobile, Relation, Tax status, Household, Owner", body: "Use Search name, email, mobile, household... to find a contact, and tick Data gaps to show contacts with missing details. With no records the list reads Nothing matches these filters. and 0 records. Tax status says how the person is taxed, which matters for what can be sold to them. Data gaps shows only contacts with missing details, so you can see whose record needs filling in. Fewer data gaps is better: a contact with a missing mobile number cannot be called, so fill the gaps first." },
        ],
      },
      {
        id: "10.4",
        number: "10.4",
        title: "Leads",
        steps: [
          { id: "10.4-1", title: "Click the Leads tab", body: "The list opens with 0 records. Leads are people who have shown interest but are not clients yet. A lead is a person who has shown interest but is not a client yet. Leads move through five stages until they become a client or are lost, so the firm can see which enquiries are close to a sale and which have gone cold. This tab lists them all, so no enquiry is lost." },
          { id: "10.4-2", title: "Click + New lead", body: "Use this when a new enquiry comes in, for example from the website, the SIP calculator, a blog, a referral or the crossword game, so it is recorded the same day and someone follows it up." },
          { id: "10.4-3", title: "Type the Name, Email and Mobile, pick the Source, add Notes", body: "Type the Name, Email and Mobile, pick the Source, and add Notes if needed. Name is required. Add lead adds the lead. Name is required because a lead needs a name to follow up. Source says where the enquiry came from, so the firm knows which channel brings people in and which ones do not work." },
          { id: "10.4-4", title: "Read the board: five stages, New to Lost", body: "The five stages are New, Contacted, Qualified, Converted and Lost. Each stage shows its count and Empty when it holds no leads. The note at the top reads: Every prospect enquiry, grouped by stage. Convert a qualified lead to create their customer account and household in one step. The board groups leads by stage, so you can see at a glance how many are new and how many are close to becoming clients. New means not yet called, Contacted means spoken to, Qualified means ready to buy, Converted means now a client, and Lost means they will not proceed. More leads in Converted is better and more in Lost is worse, because Converted means new business and Lost means effort spent for nothing. A lead sitting in New for a long time is the one to chase first. Converting a qualified lead creates their customer account and household in one step, so you do not have to type the same details twice." },
        ],
      },
      {
        id: "10.5",
        number: "10.5",
        title: "Opportunities",
        steps: [
          { id: "10.5-1", title: "Click the Opportunities tab", body: "The board opens with 0 open opportunities and a pipeline value of Rs 0. Opportunities are possible sales, and the pipeline value is the total money those sales would bring in if they all closed. An opportunity is a possible sale: a mutual fund, a corporate fixed deposit or a PMS investment a client may make. The board shows where each one stands, so the firm knows which sales are close and which need work. This tab opens on the board, which shows where each possible sale stands." },
          { id: "10.5-2", title: "Read the Board view: pick the product, read the six stages", body: "The Board view opens by default. Pick the product. The product pills are Mutual Funds, Corporate FDs and PMS. Mutual Funds is picked when the page opens. The six stages are Illustration, Discussion, Invested, Sip Active, Won and Lost. Each stage shows its count and value and reads No opportunities here yet. when it holds none. The product pills pick which kind of sale you are looking at: Mutual Funds, Corporate FDs (fixed deposits) or PMS (portfolio management services). The stages are the steps of a sale: Illustration is the first workings shown to the client, Discussion is the talk that follows, Invested means money is in, Sip Active means a monthly SIP is running, Won means the sale closed, and Lost means it did not. More in Won is better and more in Lost is worse. A sale sitting in Discussion for weeks is the one to chase, because it is neither won nor lost yet." },
          { id: "10.5-3", title: "Click New opportunity", body: "Use this when a client may buy something and you want to track the sale, so it is not forgotten and its stage is always visible." },
          { id: "10.5-4", title: "Pick the Household and Product, type the Title and Amount, pick the Riskometer", body: "Pick the Household and the Product (Mutual Funds, Corporate FDs or PMS), type the Title and the Amount (Rs), pick the Expected close date, and add the AMFI scheme code if there is one. Pick the Riskometer: From the scheme's category, or 1 Low, 2 Low to Moderate, 3 Moderate, 4 Moderately High, 5 High, 6 Very High. Create adds the opportunity. Cancel leaves the form without adding anything. The Household links the sale to a family, and the Amount is the money involved. The Riskometer is the risk level of the fund, from 1 Low to 6 Very High, and it helps the client see how much risk the investment carries, which is part of deciding whether it suits them. Which direction is better for risk depends on the client, not on the number: a lower number means less risk and usually steadier but smaller returns, while a higher number means more risk with bigger ups and downs. A young investor saving for 20 years can usually take a higher number; someone who needs the money next year should stay low. Expected close is the date you think the sale will finish, so the pipeline stays honest. The AMFI scheme code links the sale to the exact fund." },
          { id: "10.5-5", title: "Read the list: switch to Table view", body: "Switch to Table to see the columns Opportunity, Product, Stage, Amount, Prob., Household, Owner and Expected close. Use Search opportunities... and the Product, Stage and Owner filters. With no records the list reads Nothing matches these filters. and 0 records. Table view shows the sales as rows, which is easier to read when there are many. Prob. is short for probability, how likely the sale is to close, as a percentage. Higher probability is better: a sale at 90% is nearly certain, while one at 10% probably will not happen. Use it to judge where the real money is. For example, a Rs 10 lakh sale at 90% is worth about Rs 9 lakh of expected business, while a Rs 20 lakh sale at 10% is worth only about Rs 2 lakh, so the smaller sale at high probability is the better one to chase." },
        ],
      },
      {
        id: "10.6",
        number: "10.6",
        title: "Tasks",
        steps: [
          { id: "10.6-1", title: "Click the Tasks tab", body: "The list opens with 0 records. Tasks are the follow-up work for a relationship manager, such as a call or a meeting. A task is a piece of follow-up work for a relationship manager, such as a call or a meeting. The agenda groups tasks by when they are due, so the most urgent work comes first. This tab lists them all so nothing is forgotten." },
          { id: "10.6-2", title: "Click + New task", body: "Use this when something needs doing for a client and you want it recorded, with a due date and an owner, so it is not forgotten." },
          { id: "10.6-3", title: "Click Agenda and new task to open the RM agenda", body: "Click Agenda and new task to open the RM agenda and the new task form. The RM agenda is the day's work list for the relationship manager, grouped by when each task is due, so the most urgent work comes first." },
          { id: "10.6-4", title: "Pick the Type, Due on date and time, and type the Subject", body: "Pick the Type (followup, call, meeting, note, email, whatsapp or review), pick the Due on date and time, and type the Subject. Add Notes, Household ID, Customer ID and Opportunity ID if needed, and pick Assign to (Unassigned, Admin, Debabrata Mukherjee or admins). Create task adds the task. Close leaves the form without adding anything. Type picks what kind of work it is, Due on sets when it must be done, and Subject says what it is about, for example Call to confirm SIP debit date. Assign to picks who does it. The Household, Customer and Opportunity IDs link the task to the right record, so anyone opening the task can see the full story. An unassigned task is the risky one: nobody owns it, so check the Unassigned list first." },
          { id: "10.6-5", title: "Read the agenda groups: Overdue, Due today, Upcoming, No due date, Completed", body: "Overdue reads Nothing overdue. Nice work. when nothing is overdue. The other groups are Due today, Upcoming, No due date and Completed. The groups sort tasks by due date, so the overdue ones stand out first. Overdue means the due date has passed and the work is still open, which is the first thing to clear each morning. Fewer overdue tasks is better, and 0 is the best number. Due today is next, then Upcoming. A task with No due date is the risky one, because nothing pushes it to be done, so give it a date." },
        ],
      },
      {
        id: "10.7",
        number: "10.7",
        title: "Deadlines",
        steps: [
          { id: "10.7-1", title: "Click the Deadlines tab", body: "The list opens with 0 items. Deadlines are dates that must not be missed, such as an SIP debit, a policy renewal or an FD maturity. A deadline is a date that must not be missed, such as an SIP date, a policy renewal or an FD maturity. This tab lists what is coming up in the next 30 days, so the firm sees it before it arrives." },
          { id: "10.7-2", title: "Click + Add deadline / policy at the top right", body: "Use this when a new SIP, policy or FD needs a reminder, so it is tracked from the start and not missed." },
          { id: "10.7-3", title: "Pick the Household and Instrument type, type the scheme, folio and amount", body: "Pick the Household and the Instrument type (SIP, SWP, Top up, MF or PMS), type the Scheme / Fund, the Folio / SIP Reg no., the SIP Amount (Rs) and the Next SIP date. Save adds the deadline. Cancel leaves the form without adding anything. Instrument type says what the deadline is for: SIP is a monthly investment, SWP is a monthly withdrawal, Top up adds money to an SIP, MF is a mutual fund and PMS is a portfolio management service. Folio / SIP Reg no. is the account number of the investment, so the right one is tracked. Next SIP date is the date the next debit happens, which is the date that must not be missed." },
          { id: "10.7-4", title: "Read the list: Instrument / Policy, Client, Due / Renewal date, Amount / Premium", body: "The window reads Next 30 days when the page opens, and the list reads Nothing due in the next 30 days. when nothing is due. The window picks how far ahead to look: next 30, 60 or 90 days. Widen it when you plan ahead, and keep it at 30 days for the daily check, so the list stays short and the urgent items stand out. A shorter window is better for the daily check because only the nearest dates show; a longer window is better for planning because nothing is hidden. For example, an FD maturing in 45 days will not show in the 30-day window, so switch to 60 days when you plan the month ahead." },
        ],
      },
    ],
  },
  {
    id: "p11",
    number: 11,
    title: "HRMS",
    dtpPage: 227,
    href: "https://fundhorizon.website/backoffice/hrms",
    intro: "HRMS is short for Human Resources and Payroll. The page holds staff records, ID cards, letters, payroll and attendance. The heading reads Human Resources and Payroll. Three buttons sit at the top right of every HRMS screen: + Add Employee, Letter Generator and Issue ID Card. HRMS is the firm's people system. It holds who works here, what they are paid, whether they are in today, and the letters the firm writes for them. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "11.1",
        number: "11.1",
        title: "Overview and KPIs",
        steps: [
          { id: "11.1-1", title: "Use the three buttons at the top right", body: "Use the three buttons at the top right: + Add Employee opens the new employee form, Letter Generator opens the letter generator, and Issue ID Card opens the ID card form. These three buttons sit on every HRMS screen, so you can start the three most common jobs from anywhere in HRMS, without going back to the home tab." },
          { id: "11.1-2", title: "Read the five cards", body: "Total headcount 1 (1 Active, 0 Probation). Monthly payroll outflow Rs 0 (Statutory PF 12% and PT Rs 200 Compliant). Today's attendance 1/1 (0 WFH, 0 Absent). Pending leave approvals 0. ID cards and badges 2 (0 Dispatched, QR Verified). These five cards are the headline numbers of HRMS. Headcount is how many staff there are, and Active means working here now while Probation means still in the trial period. Payroll outflow is the money paid out each month; PF is Provident Fund, the retirement saving, at 12% by law, and PT is Professional Tax, Rs 200 a month, and Compliant means both are being paid as the law asks. Attendance 1/1 means the one staff member is in, WFH means working from home, and ID cards 2 means two cards have been made, of which 0 have been handed out. Higher attendance is better, and 1/1 is the best it can be; lower pending leave approvals is better, and 0 means nothing is waiting; more ID cards dispatched is better, and 0 dispatched means both cards are still waiting to be handed over. Payroll outflow of Rs 0 is not good or bad by itself: it is Rs 0 here because the one staff member is an intern on Rs 0 CTC, not because pay was missed. For example, if a second person joined on Rs 6,00,000 a year, the headcount would read 2 and the monthly outflow would rise by about Rs 50,000." },
          { id: "11.1-3", title: "Read the Monthly Payroll Runs table", body: "November 2026 shows 1 staff, Rs 0 gross pay, Rs 0 deductions, Rs 0 net payout, and the status GENERATED. Department Distribution shows Wealth Advisory 1 (100%). The Monthly Payroll Runs table is the record of each month's pay run. Gross pay is the pay before anything is taken off, deductions are what is taken off, and net payout is what the person gets. GENERATED means the run has been worked out but not yet paid. Department Distribution shows how the staff are spread across teams: the one person is in Wealth Advisory, which is 100% of the staff. For example, if the firm hired one person in Research, the split would read Wealth Advisory 1 (50%) and Research and Analytics 1 (50%)." },
        ],
      },
      {
        id: "11.2",
        number: "11.2",
        title: "Employees",
        steps: [
          { id: "11.2-1", title: "Click the Employees (1) tab", body: "The number in brackets is how many staff records there are, so you can see the size of the team at a glance. The Employees tab is the staff register. It holds one row per person, with their job, joining date, pay and status, so the firm always knows who works here and on what terms." },
          { id: "11.2-2", title: "Read the employee row: FH-006 SUBHASHISH MUKHERJEE", body: "FH-006 SUBHASHISH MUKHERJEE, Intern, Wealth Advisory, joined 2026-10-26, Annual CTC Rs 0, status ACTIVE. The Actions column shows Edit, ID Card, Letter and Delete. The row is the staff record. FH-006 is the staff number, Intern is the job, Wealth Advisory is the team, and the joining date is the first day at work. CTC is short for Cost to Company, the total yearly pay. ACTIVE means the person is working here now. The Actions column holds what you can do with that person: Edit changes their details, ID Card makes their card, Letter writes them a letter, and Delete removes the record." },
          { id: "11.2-3", title: "Click Add New Employee at the top right to open the form", body: "Use this when a new person joins the firm, so their record is made on day one and their pay, card and letters can follow." },
          { id: "11.2-4", title: "Fill the form: Emp Code, name, email, designation, department, dates", body: "Fill the form. Emp Code is prefilled as FH-007. Type the Full Name and Email, pick the Designation and the Department (Wealth Advisory, Research and Analytics, Operations, Client Services, Compliance or Information Technology), pick the Joining Date and the Employment Status, and pick the Reporting Manager. Emp Code is the staff number, and it is filled in for you as the next number in line, so you do not have to invent one. Designation is the job title, Department is the team, Joining Date is the first day at work, Employment Status says whether the person is on probation or confirmed, and Reporting Manager is the person the new staff member reports to." },
          { id: "11.2-5", title: "Type the Annual CTC and read the auto-computed schedule", body: "Type the Annual CTC (INR) and read the auto-computed schedule. For Rs 12,00,000 a year the schedule shows Monthly Gross Rs 1,00,000, Basic Pay (50%) Rs 50,000, HRA (50% of Basic) Rs 25,000, Special Allowance Rs 25,000, Provident Fund (12%) -Rs 6,000, Professional Tax -Rs 200, Estimated Monthly TDS -Rs 5,000, and Estimated Net Take-Home Rs 88,800. The schedule is worked out from the yearly CTC, and the maths is shown on screen. Monthly Gross is the yearly CTC divided by 12: Rs 12,00,000 divided by 12 is Rs 1,00,000. Basic Pay is 50% of the monthly gross, which is Rs 50,000. HRA, the house rent allowance, is 50% of Basic, which is Rs 25,000. Special Allowance is what is left of the gross after Basic and HRA: Rs 1,00,000 minus Rs 50,000 minus Rs 25,000 is Rs 25,000. Provident Fund is 12% of Basic: 12% of Rs 50,000 is Rs 6,000. Professional Tax is a fixed Rs 200 a month. Estimated Monthly TDS is the income tax worked out for the month, Rs 5,000 here. Net Take-Home is the gross minus all the deductions: Rs 1,00,000 minus Rs 6,000 minus Rs 200 minus Rs 5,000 is Rs 88,800. A higher Basic Pay means a higher Provident Fund, which is more retirement saving, but it also means a lower take-home today, because more is taken off. Read this schedule before you quote a salary, because the take-home is what the person actually gets each month." },
        ],
      },
      {
        id: "11.3",
        number: "11.3",
        title: "ID Cards and QR",
        steps: [
          { id: "11.3-1", title: "Click the ID Cards and QR (2) tab", body: "The number in brackets is how many ID cards there are. ID cards are the staff identity cards. Each card has a QR code that can be scanned to check the person is who they say they are, so the card proves identity as well as showing it." },
          { id: "11.3-2", title: "Read the two cards: IDC-FH-006-02 and IDC-FH-006-01", body: "IDC-FH-006-02, issued 25 Nov 2026, valid to 25 Nov 2029, QR code FHV-443FEA1D. IDC-FH-006-01, issued 05 Nov 2026, valid to 05 Nov 2027, QR code FHV-1D478B8C. Both read PENDING DISPATCH. The Actions column shows Preview, CR80 PDF, Print Sheet, Dispatch and Delete. Each card has an ID number, an issue date, a valid-to date and a QR code. The QR code is a square barcode that can be scanned to check the card is genuine and the person is who they say they are. PENDING DISPATCH means the card is made but has not been given to the person yet. The actions are: Preview to look at the card, CR80 PDF to download it in card size, Print Sheet to print it, Dispatch to record that it has been handed over, and Delete to remove it. For example, IDC-FH-006-02 was issued on 25 Nov 2026 and runs to 25 Nov 2029, so it is valid for 3 years, while IDC-FH-006-01 runs to 05 Nov 2027, so it is valid for 2 years; the longer one needs replacing later. More cards dispatched is better: 0 dispatched means both are still waiting to be handed over." },
          { id: "11.3-3", title: "Click + Issue Single ID Card to open the form", body: "Use this when a staff member needs a new ID card, for example when they join or when their old card runs out." },
          { id: "11.3-4", title: "Pick the employee, the Blood Group and the Validity Period", body: "Pick the employee, the Blood Group and the Validity Period. 3 Years (Recommended) is picked when the form opens. Blood Group is on the card so it is known in an emergency. Validity Period is how long the card works for, and three years is picked by default because it is the recommended length. A longer validity means the card is replaced less often, but an old photo stays on it longer." },
          { id: "11.3-5", title: "Read the Standard Issue Specifications", body: "Vertical CR80 54mm x 85.6mm PVC layout, tamper-proof online verification QR integration, and Authorized Signatory Mr. Manohar Hemdev (Partner). CR80 is the standard credit-card size for an ID card, 54mm by 85.6mm, printed on PVC plastic, and vertical means the card stands tall. Tamper-proof online verification means the QR code can be checked online and cannot be faked. The Authorized Signatory is the partner whose signature makes the card official." },
        ],
      },
      {
        id: "11.4",
        number: "11.4",
        title: "Document and Letter Generator",
        steps: [
          { id: "11.4-1", title: "Click the Document and Letter Generator tab", body: "This tab writes the standard HR letters from templates. The letter generator writes the standard HR letters, such as offer letters and certificates, from a template. You pick the letter type and the letter appears as a preview, so a letter is made in minutes instead of typed from scratch." },
          { id: "11.4-2", title: "Pick the Document Type", body: "The options are Internship Offer Letter (Sample Paper - Mr. Manohar), Internship Offer Letter, Appointment Letter, Salary Certificate and Relieving Letter. Document Type is the kind of letter. An offer letter is given when someone is offered a job, an appointment letter confirms the job once they join, a salary certificate states the pay, and a relieving letter confirms the person has left. The sample paper is an example letter to copy from." },
          { id: "11.4-3", title: "Read the live preview", body: "The preview shows the letter as it will print. The letter on screen is the Internship Offer for Financial Analyst, addressed to Debabrata Mukherjee, dated October 12, 2026. The live preview shows the letter exactly as it will print, so check it before you use it: the name, the date, the job title and the salary must all be right, because this is the letter the person receives." },
        ],
      },
      {
        id: "11.5",
        number: "11.5",
        title: "Indian Payroll and Payslips",
        steps: [
          { id: "11.5-1", title: "Click the Indian Payroll and Payslips tab", body: "This tab runs the monthly pay and shows the payslips. Payroll is the monthly pay run. This tab runs the pay for a month and shows the payslips for each staff member, so it is where the firm's pay is worked out each month." },
          { id: "11.5-2", title: "Pick the month and year, then click Execute Monthly Payroll Run", body: "The top of the tab shows the month and year pickers and the Execute Monthly Payroll Run button. December 2026 is picked when the tab opens. The month and year pickers choose which month's pay to run. Execute Monthly Payroll Run works out the pay for that month for all staff, so run it once the month is over and the attendance is final. Running it twice for the same month would work the pay out twice, so run it once." },
          { id: "11.5-3", title: "Read the run: November 2026, 1 Staff, Rs 0", body: "Pick the run from Select Run: November 2026, 1 Staff, Rs 0. The table shows SUBHASHISH MUKHERJEE, worked 1/30d, Basic Rs 0, HRA Rs 0, Special All. Rs 0, Gross Pay Rs 0, PF (12%) Rs 0, PT / TDS Rs 0, Net Pay Rs 0, status GENERATED, and the actions PDF and Dispatch. Select Run picks a month that has already been run, so you can look at it again. Worked 1/30d means the person worked 1 day out of 30 in the month. Basic is the core pay, HRA is the house rent allowance, Special All. is the special allowance, Gross Pay is the pay before deductions, PF is the provident fund taken off, PT / TDS is the professional tax and income tax taken off, and Net Pay is what the person gets. GENERATED means the run has been worked out but not yet paid. PDF downloads the payslip, and Dispatch sends it to the person. All the amounts are Rs 0 here because the one staff member is an intern on Rs 0 CTC, so there is no pay to work out. For example, if the person had worked 30 days instead of 1, the worked figure would read 30/30d and the pay would be the full month's amount, not a part of it." },
        ],
      },
      {
        id: "11.6",
        number: "11.6",
        title: "Attendance and Leaves",
        steps: [
          { id: "11.6-1", title: "Click the Attendance and Leaves tab", body: "This tab records who is present each day and takes leave requests. Attendance records who is present each day, and leaves record time off. This tab marks attendance and takes leave requests, so it is the record of who worked and who was away." },
          { id: "11.6-2", title: "Read the top of the tab: DATE picker, Mark All Present Today, Apply Leave Request", body: "The DATE picker picks which day you are marking. The date on screen is 12/07/2026. Mark All Present Today marks everyone present in one click, instead of marking each person separately, so use it on a normal day when the whole team is in." },
          { id: "11.6-3", title: "Read the Daily Punch Register", body: "SUBHASHISH MUKHERJEE, FH-006, Wealth Advisory, shows PRESENT picked, with WFH, Half Day and ABSENT beside it. Leave Requests reads No leave requests submitted. The Daily Punch Register is the day's attendance list. PRESENT means the person is in, WFH means working from home, Half Day means present for half the day, and ABSENT means not in. Mark the right one for each person, because attendance decides the pay: an ABSENT day is not paid, while a Half Day is paid in part. Leave Requests shows the leave people have asked for. More PRESENT days is better, because it means the team is in and working; more ABSENT days is worse, because the work does not get done and the pay is cut." },
          { id: "11.6-4", title: "Click Apply Leave Request and pick the Employee and Leave Type", body: "Click Apply Leave Request to open the form. Pick the Employee and the Leave Type: Casual Leave (CL), Sick Leave (SL), Earned Leave (EL) or Leave Without Pay (LWP). Leave Type is the kind of leave. Casual Leave (CL) is short personal leave, Sick Leave (SL) is leave for illness, Earned Leave (EL) is leave earned by working, and Leave Without Pay (LWP) is leave with no pay. Pick the right type, because it decides whether the days are paid: CL, SL and EL are paid leave, while LWP is not paid, so a day on LWP means a day's pay is cut." },
          { id: "11.6-5", title: "Pick the Start Date and End Date, check Total Days, and type the Reason", body: "The form on screen shows 12/07/2026 to 12/07/2026, Total Days 1. Submit Request is the button at the foot of the form. Cancel leaves the form without sending anything. Start Date and End Date are the first and last days of the leave, and Total Days is worked out from them, so check it matches the days you mean. For example, 12/07/2026 to 12/07/2026 is one day, so Total Days reads 1; a request from 12/07/2026 to 14/07/2026 would read 3 days. Reason says why the leave is needed, so the approver can decide. Submit Request sends it for approval, and Cancel drops it." },
        ],
      },
    ],
  },
];

// New Joiner Process Note (DTP 8.2, Academy).
// The DTP describes the note's shell only: its title, its 10 section names,
// that Monthly Valuation is an 8-step checklist, and that Suggested First Week
// runs Day 1 to Day 5 with a Print this checklist button and Mark Day as
// complete checkboxes. The DTP does not print the inner text of the 10 sections,
// the eight Monthly Valuation steps, or the Day 1 to Day 5 tasks, so none of
// that is invented here. Section bodies below say only what the DTP says.
// Checklist items and days are given as tickable structure with an honest note
// where the DTP does not supply the text.

export type NewJoinerChecklistItem = { id: string; label: string; note: string };
export type NewJoinerDay = { day: number; label: string; body: string };
export type NewJoinerSection = {
  id: string;
  number: number;
  title: string;
  body: string;
  checklist?: NewJoinerChecklistItem[];
  days?: NewJoinerDay[];
};

export const NEW_JOINER_PROCESS_NOTE = {
  title: "Fund Horizon - New Joiner Process Note",
  date: "Nov 24 2026",
  kind: "Internal SOP and Onboarding",
  sections: [
    { id: "nj1", number: 1, title: "What is FH?", body: "What Fund Horizon is. The first of the 10 sections of the new joiner SOP (Standard Operating Procedure), the written guide to how the firm works. A new joiner works through the 10 sections in the first week." },
    { id: "nj2", number: 2, title: "Work at a Glance", body: "The work at a glance: the job in short. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    { id: "nj3", number: 3, title: "Research", body: "Research: how the firm researches funds, PMS strategies and shares. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    { id: "nj4", number: 4, title: "Forms", body: "Forms: the forms used in daily work. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    {
      id: "nj5",
      number: 5,
      title: "Monthly Valuation",
      body: "The monthly client valuation routine, written as an 8-step checklist so no step is missed. A checklist beats memory; ticking each step proves the valuation was done fully.",
      checklist: [
        { id: "nj5-1", label: "Step 1", note: "Step text is in the Process Note itself; the DTP names this as step 1 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-2", label: "Step 2", note: "Step text is in the Process Note itself; the DTP names this as step 2 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-3", label: "Step 3", note: "Step text is in the Process Note itself; the DTP names this as step 3 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-4", label: "Step 4", note: "Step text is in the Process Note itself; the DTP names this as step 4 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-5", label: "Step 5", note: "Step text is in the Process Note itself; the DTP names this as step 5 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-6", label: "Step 6", note: "Step text is in the Process Note itself; the DTP names this as step 6 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-7", label: "Step 7", note: "Step text is in the Process Note itself; the DTP names this as step 7 of the 8-step Monthly Valuation checklist but does not print the step text." },
        { id: "nj5-8", label: "Step 8", note: "Step text is in the Process Note itself; the DTP names this as step 8 of the 8-step Monthly Valuation checklist but does not print the step text." },
      ],
    },
    { id: "nj6", number: 6, title: "Portfolio Review", body: "Portfolio Review: how a client portfolio review is done. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    { id: "nj7", number: 7, title: "CRM", body: "CRM: how client records are kept in the CRM (Client relationship manager), the firm's client records for households, contacts, leads, opportunities, tasks and deadlines. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    { id: "nj8", number: 8, title: "Recurring Tasks", body: "Recurring Tasks: the tasks that repeat, and when they are done. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    { id: "nj9", number: 9, title: "Golden Rules", body: "Golden Rules: the rules a new joiner must always follow. One of the 10 sections of the new joiner SOP, worked through in the first week." },
    {
      id: "nj10",
      number: 10,
      title: "Suggested First Week",
      body: "The first-week plan, Day 1 to Day 5, with a Print this checklist button and Mark Day as complete checkboxes. Follow Suggested First Week day by day, tick Mark Day as complete at the end of each day, and print the checklist if a paper copy is needed. More days marked complete is better, because Day 1 to Day 5 is the first-week plan, and an unmarked day means that day's work is still open.",
      days: [
        { day: 1, label: "Day 1", body: "Work through the Process Note in order; tick Mark Day as complete at the end of the day." },
        { day: 2, label: "Day 2", body: "Work through the Process Note in order; tick Mark Day as complete at the end of the day." },
        { day: 3, label: "Day 3", body: "Work through the Process Note in order; tick Mark Day as complete at the end of the day." },
        { day: 4, label: "Day 4", body: "Work through the Process Note in order; tick Mark Day as complete at the end of the day." },
        { day: 5, label: "Day 5", body: "Work through the Process Note in order; tick Mark Day as complete at the end of the day." },
      ],
    },
  ] as NewJoinerSection[],
};
