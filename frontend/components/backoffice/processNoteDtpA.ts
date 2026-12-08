// Fund Horizon Process Note - web data draft.
// Source: "Fund Horizon - Backoffice - Desktop Procedure" (DTP), 237 pages,
// created by Debabrata Mukherjee, last revision 7 December 2026, Version 1.0.
// Every step below comes from the DTP text. Figures are quoted only where the
// DTP gives them. No market content (no Nifty hero, index tiles, Breadth,
// Flows, Biggest moves, Sectors today) and no password or credential appears.
// Simple English only; every label is explained on first use.

// Chunk A: phases 1 to 3 (Overview, Service Desk, PMS Tracker).
// Split from dtp-data.ts; ids, titles and bodies are copied exactly.
// Keep this file under 100KB so it fits one connector push.

import type { ProcessNotePhase } from "./processNoteDtp";

export const PROCESS_NOTE_PHASES_A: ProcessNotePhase[] = [
  {
    id: "p1",
    number: 1,
    title: "Overview",
    dtpPage: 3,
    href: "https://fundhorizon.website/backoffice",
    intro: "The backoffice home page. Open it at https://fundhorizon.website/backoffice. Sign in first, then use the header, the Terminal Navigation row and Universal search to reach any part of the backoffice.",
    topics: [
      {
        id: "1.1",
        number: "1.1",
        title: "Sign in",
        steps: [
          { id: "1.1-1", title: "Open the Fund Horizon site and click Staff log in", body: "Type https://fundhorizon.website in the browser address bar. The landing page opens with a centred Staff log in button; click it." },
          { id: "1.1-2", title: "Check the login page", body: "The login page opens at https://fundhorizon.website/login and reads SECURE STAFF PORTAL and Welcome to Fund Horizon, with an empty Email field and an empty Password field." },
          { id: "1.1-3", title: "Enter the staff sign-in details and click Log in as Staff", body: "Enter the staff admin email in the Email field and the staff admin password in the Password field, then click Log in as Staff." },
          { id: "1.1-4", title: "Check the backoffice home opened", body: "The backoffice home opens at https://fundhorizon.website/backoffice. The User menu button at the top right shows the signed-in account." },
        ],
      },
      {
        id: "1.2",
        number: "1.2",
        title: "Top header and Terminal Navigation",
        steps: [
          { id: "1.2-5", title: "Use the header search", body: "Click the header search box at the top of the page and type to search customers, leads, households and modules." },
          { id: "1.2-6", title: "Open the User menu", body: "Click the A button at the top right. The menu shows Admin, username admin, the ADMIN badge, and Log Out." },
          { id: "1.2-7", title: "Read the Terminal Navigation row", body: "OVERVIEW is active and underlined. The row lists, in order: OVERVIEW, SERVICE DESK, PMS TRACKER, MUTUAL FUNDS, EQUITIES, CRM, OPERATIONS, HRMS, RISK PROFILING, ACADEMY, SETTINGS. MUTUAL FUNDS and SETTINGS have expanders, and Reorder tabs and EDIT sit at the right." },
        ],
      },
      {
        id: "1.3",
        number: "1.3",
        title: "Universal search",
        steps: [
          { id: "1.3-8", title: "Type in the Universal search box", body: "Click Search everything... and type. Universal search searches the whole backoffice, not just one page." },
          { id: "1.3-9", title: "Set the search scope", body: "The scope is All when the page opens. The scope list is: All, Mutual funds, Fund managers, PMS funds, AMCs, CRM records, News and notes, Markets, Official forms, Modules. The same labels appear as scope filter buttons under the box, with All pressed. Click Search to run the search." },
        ],
      },
    ],
  },
  {
    id: "p2",
    number: 2,
    title: "Service Desk",
    dtpPage: 7,
    href: "https://fundhorizon.website/backoffice/service-desk",
    intro: "The Service Desk is where the team tracks and answers client queries. A query is a question or problem a client has raised, and each query gets a ticket, which is its reference number. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "2.1",
        number: "2.1",
        title: "Open the Service Desk",
        steps: [
          { id: "2.1-1", title: "Click SERVICE DESK in the top navigation bar", body: "This opens the Service Desk, the page where the team tracks and answers client queries." },
          { id: "2.1-2", title: "Read the page heading", body: "The page opens with the heading Service desk under RESEARCH / SERVICE DESK. The heading tells you which page you are on, and the path shows that the Service Desk sits under the Research area." },
          { id: "2.1-3", title: "Read YOUR UNIVERSE on the left", body: "It reads 0 queries, 0 active, 0 urgent. This panel is a quick summary of the work in the Service Desk. If the counts are all 0 there is nothing to work on; if any count is above 0, open the list and start with the urgent queries." },
          { id: "2.1-4", title: "Read the five count cards at the top", body: "ACTIVE TICKETS 0, INCOMING (NEW) 0, IN PROGRESS 0, COMPLETED 0, URGENT TICKETS 0. Each card counts the queries in one state: Active tickets are still open, Incoming (new) have just arrived, In progress are being worked on, Completed are answered, and Urgent tickets need quick action. Start with URGENT TICKETS, then INCOMING (NEW), then IN PROGRESS." },
        ],
      },
      {
        id: "2.2",
        number: "2.2",
        title: "Search and filter queries",
        steps: [
          { id: "2.2-5", title: "Type in the search box to find one query fast", body: "Its placeholder reads Search by ticket ID (e.g. SR-XXXXXX), client name, or keywords... A ticket ID is the reference number of a query. You can also search by the client name or by a word in the query. Use it when a client calls about a query and you need their record fast." },
          { id: "2.2-6", title: "Click All queries under STATUS to show every query", body: "STATUS is the stage a query is in. All queries shows every query whatever its stage. Use it when you want the full picture of the work." },
          { id: "2.2-7", title: "Click Incoming to show new queries only", body: "Incoming means a query that has just arrived and nobody has started on yet. New queries are the first work of the day, so check Incoming first each morning." },
          { id: "2.2-8", title: "Click In progress, Waiting on client / RTA, Completed or Cancelled", body: "Each shows the queries in that state. In progress means someone is already working on it. Waiting on client / RTA means the team is waiting for the client or the RTA to reply. RTA is the Registrar and Transfer Agent, the company that keeps the fund records. Completed means the query is answered and closed. Cancelled means the query was stopped without an answer, so check why it was cancelled before you close it." },
          { id: "2.2-9", title: "Open the Priority filter", body: "It reads All priorities. The list holds All priorities, Urgent, High, Medium and Low. Priority is how urgent a query is; Urgent is the most pressing, then High, Medium and Low. Work Urgent first, because those queries need the quickest answer." },
          { id: "2.2-10", title: "Open the Category filter", body: "It reads All categories. The list holds All categories, Operational, Recommendation or investment and Other. Category is what the query is about: Operational means a day-to-day process matter such as a form or a statement, Recommendation or investment means a question about a fund or a strategy the team has suggested, and Other covers anything else." },
          { id: "2.2-11", title: "Click Reset filters to clear the search and the filters", body: "Resetting shows the full list again. Use it when a search or filter has hidden the queries you want. Resetting clears them all at once, which is faster than clearing each filter one by one." },
        ],
      },
      {
        id: "2.3",
        number: "2.3",
        title: "The query list",
        steps: [
          { id: "2.3-12", title: "Read the empty-list message", body: "With no queries, the list shows No queries match the selected criteria, with the line Try clearing search or changing status filter. This message means your search or filters match no query; it is not an error. An empty list is good news when the desk is clear, and a warning when you expected queries to be there, so check that your filters are not hiding them." },
          { id: "2.3-13", title: "Click Export Log to download the query list", body: "Export Log at the top right downloads the query list as a file, so you can keep a copy or share it outside the backoffice. Export when you need a record outside the backoffice, not every day." },
          { id: "2.3-14", title: "Click + New Service Query to start a new query", body: "Use this when a client raises a new question or problem, to record it as a query so it can be tracked until it is answered. Record the client name and the question, so the query can be found again later. A new query starts as Incoming, which is the first state in the list." },
        ],
      },
      {
        id: "2.4",
        number: "2.4",
        title: "Integrated Tools",
        steps: [
          { id: "2.4-15", title: "Use the first row of Integrated Tools", body: "The panel links to other parts of the backoffice. First row: PMS tracker, Recommended mutual funds, Recommended PMS and Mutual fund overlap. PMS tracker opens the PMS strategy list, Recommended mutual funds opens the funds the team has marked as picks, Recommended PMS opens the recommended PMS strategies, and Mutual fund overlap shows where two funds hold the same shares. Use the tool that fits the question, not all of them." },
          { id: "2.4-16", title: "Use the second row of Integrated Tools", body: "Second row: Investment proposal, Operations Forms and Sent emails. Investment proposal opens the tool that builds a client investment proposal, Operations Forms opens the forms used in daily work, and Sent emails opens the emails already sent to clients." },
        ],
      },
    ],
  },
  {
    id: "p3",
    number: 3,
    title: "PMS Tracker",
    dtpPage: 15,
    href: "https://fundhorizon.website/backoffice/pms",
    intro: "PMS means Portfolio Management Service, a service where a manager invests client money in shares and other assets for them. The tracker lists every PMS strategy in the Fund Horizon universe and gives three views for researching them. Use it to find a strategy, compare it with its benchmark and with other strategies, and decide which ones to recommend to a client. Sign in first: follow Chapter 1, steps 1 to 4, then start this chapter signed in.",
    topics: [
      {
        id: "3.1",
        number: "3.1",
        title: "Open the PMS Tracker and read the hub",
        steps: [
          { id: "3.1-a", title: "Click PMS TRACKER in the top navigation", body: "This opens the PMS Tracker, the page where the team researches PMS strategies. A PMS strategy is one managed investment plan run by a provider. Open this page whenever a client asks about PMS or the team needs to pick a strategy." },
          { id: "3.1-b", title: "Read the heading and the line under it", body: "The heading reads PMS performance and strategy tracker, with the line: One universe. 3 ways to find your next strategy. There is one list of strategies and three ways to look at it: all strategies, recommended returns and recommended details. Use the three views to move from a wide list to a short list." },
          { id: "3.1-c", title: "Read the universe on the left: 1,851 strategies", body: "The universe is the full list of PMS strategies the tracker knows about, and the figures are as of 31 Oct 2026. Check the date before you quote a figure, so you do not use old data. A bigger universe only means more choice, not better strategies." },
          { id: "3.1-d", title: "Click APMI Disclosures at the top right", body: "APMI is the Association of Portfolio Managers in India, the body that collects PMS data. Its disclosures are the source of the returns and AUM figures in the tracker. Open them when you need to check a figure against the original source." },
          { id: "3.1-e", title: "Search by provider, strategy or manager name", body: "Type a name in Search PMS provider, strategy or manager to find one strategy fast instead of reading all 1,851 rows. Provider is the company that runs the strategy, and manager is the person who runs it." },
          { id: "3.1-f", title: "Choose an Approach from the All approaches list", body: "Approach is how a strategy invests. Equity means it buys shares, Debt means it buys bonds, Hybrid means it mixes shares and bonds, and Multi Asset means it spreads across several kinds of assets. The approach decides the risk of the strategy, so pick the approach that matches what the client can accept. No approach is better than another on its own: equity can grow more but falls more, debt is steadier but grows less." },
          { id: "3.1-g", title: "Choose a Benchmark from the BSE 500 TRI list", body: "A benchmark is a market index used to judge a strategy, by comparing the return of the strategy with the return of the index. TRI means Total Return Index, an index that counts both price gains and dividends. The FH score and signal are recalculated against the benchmark you choose, so changing the benchmark changes the score. A higher return than the benchmark is better, because it means the strategy beat the market." },
          { id: "3.1-h", title: "Click FH Recommended (9) under QUICK SCREENS", body: "FH Recommended means the strategies Fund Horizon has marked as its picks. QUICK SCREENS are ready-made filters that narrow the list in one click. Start your research here when you need a short list fast, instead of reading all 1,851 strategies. Recommended does not mean best for every client, so check the score and the minimum investment before you pick one." },
          { id: "3.1-i", title: "Click Reset filters to clear the search and filters", body: "This shows the full universe of 1,851 strategies again. Use it when a filter has hidden the strategy you want." },
        ],
      },
      {
        id: "3.2",
        number: "3.2",
        title: "View 01 - All strategies",
        steps: [
          { id: "3.2-a", title: "Click Open All strategies on card 01", body: "Card 01 opens the full list of strategies in a table, so you can read and compare them side by side." },
          { id: "3.2-b", title: "Read the count above the table", body: "It reads Showing 1-100 of 1,851 strategies, Page 1 / 19. This means the first 100 rows of the 1,851 are on this page, and there are 19 pages of 100 rows. The count tells you how much of the universe you are seeing." },
          { id: "3.2-c", title: "Read a row from left to right", body: "The first row is Enam India Equity Portfolio, Enam Asset Management Company Pvt Ltd, Equity, AUM Rs 21,099.85 Cr, 1M -2.20%, 1Y -0.41%, 3Y CAGR +9.75%, Since Inception +16.54%, FH Score 65.5 / 100, FH Rating 4/5, FH Signal Buy. AUM is Assets Under Management, the total money in the strategy, in rupees crore. CAGR is Compound Annual Growth Rate, the steady yearly growth rate over the period. FH Score is the Fund Horizon score out of 100, and higher is better. FH Rating is the star rating from that score, out of 5 stars. FH Signal is the action the rating points to: Buy means the rating supports considering the strategy, Hold means keep what is already held, and Sell means the rating says to avoid it. To use a row, check the AUM and the 3Y return first, then the FH Score and FH Signal, and shortlist the strategies with 4 or 5 stars and a Buy signal." },
          { id: "3.2-d", title: "Check the sort: the list is sorted by AUM (Rs Cr)", body: "The arrow beside AUM (Rs Cr) shows the sort. The list is sorted by size, largest first. Click a column heading to sort by that column instead, for example by 3Y return to see the best performers first. Pick the sort that fits the question you are asking." },
          { id: "3.2-e", title: "Tick the checkbox beside a strategy to select it", body: "Ticking marks a strategy so you can work with it, for example to compare it with others in the next step." },
          { id: "3.2-f", title: "Click Compare at the top right", body: "Compare opens a side-by-side view of the strategies you ticked, so you can weigh their returns, size and FH Score against each other before you pick one. Comparing is better than reading one row alone, because a number only means something next to another number." },
          { id: "3.2-g", title: "Click Next to move to the next page", body: "Each page holds 100 strategies, so Next shows the next 100. Use it to work through the list when the strategy you want is not on the first page." },
          { id: "3.2-h", title: "Click FH Recommended (9) in the toolbar", body: "This does the same as the quick screen on the hub: it shows only the strategies Fund Horizon has marked as its picks, so you can work from a short list." },
          { id: "3.2-i", title: "Click All views at the top left to go back to the PMS hub", body: "The hub is the starting page, where the three research views are shown as cards. Go back here to switch to a different view." },
        ],
      },
      {
        id: "3.3",
        number: "3.3",
        title: "View 02 - FH Recommended: returns",
        steps: [
          { id: "3.3-a", title: "On the hub, click Explore on card 02, FH Recommended: returns", body: "Card 02 opens the recommended strategies with their returns, so you can see how each one has performed before you look at its details." },
          { id: "3.3-b", title: "Read the count above the table", body: "It reads Showing 1-9 of 9 matching - 1,851 total, Page 1 / 1. All 9 recommended strategies fit on one page. 1,851 total is the size of the full universe they were picked from, so 9 out of 1,851 is a very short list." },
          { id: "3.3-c", title: "Read the Returns Comparison vs Benchmark tab", body: "It shows 1M, 3M, 6M, 1Y, 3Y and Since Inception returns for each of the 9 strategies, with FH Score, FH Rating, FH Signal and Benchmark. A strategy is only good if it beats its benchmark, so look for steady outperformance across 1Y, 3Y and Since Inception, not one good month. For example, Buoyant 3Y +12.95% is higher than Enam 3Y +9.75%, so Buoyant grew faster over 3 years, but Buoyant 1Y -2.98% is lower than Enam 1Y -0.41%, so Buoyant lost more over the last year." },
          { id: "3.3-d", title: "Read a row, then click the strategy name", body: "The first row is Buoyant Opportunities PMS, Buoyant Capital Pvt Ltd, 1M -2.54%, 1Y -2.98%, 3Y +12.95%, Since Inception +19.50%, FH Score 60.3 / 100, FH Rating 3/5, FH Signal Hold. FH Score 60.3 / 100 is a middle score, FH Rating 3/5 is 3 stars out of 5, and FH Signal Hold means the rating says to keep what is already held and not to add. Clicking the strategy name opens its factsheet and history, which give more detail than the table row. Use the factsheet to check a strategy before you recommend it." },
          { id: "3.3-e", title: "Click the Fund Details and Structure tab", body: "This tab swaps the returns for the structure of each strategy: what kind it is, how big it is, the smallest amount needed to invest, when it started and who manages it. Check this tab before you recommend a strategy, because a good return does not help if the client cannot meet the minimum investment." },
          { id: "3.3-f", title: "Read the Min Investment column", body: "Every strategy in this view shows Rs 50,00,000. Min Investment is the smallest amount a client must invest to join a strategy. Rs 50,00,000 is Rs 50 lakh, the usual minimum for a PMS. A client with less than Rs 50 lakh to invest cannot join these strategies at all. Here every strategy shows the same Rs 50,00,000, so the minimum does not separate them; the choice must come from score, returns and fit." },
          { id: "3.3-g", title: "Read a row from left to right", body: "STALLION ASSET CORE FUND, Stallion Asset Pvt Ltd, Equity, AUM Rs 10,673.62 Cr, Inception 2018-10-22, Principal Officer AMIT MOHANLAL JESWANI, FH Score 94 / 100, FH Rating 5/5, FH Signal Buy. Inception 2018-10-22 is the start date, 22 October 2018, so the strategy has a long track record to judge. Principal Officer is the person in charge of the strategy. FH Score 94 / 100 is a high score, FH Rating 5/5 is the top star rating, and FH Signal Buy means the rating supports considering the strategy. Use a row like this as a shortlist pick: high score, top rating and a Buy signal together mark a strategy worth a closer look." },
        ],
      },
      {
        id: "3.4",
        number: "3.4",
        title: "View 03 - FH Recommended: details",
        steps: [
          { id: "3.4-a", title: "On the hub, click Explore on card 03, FH Recommended: details", body: "Card 03 opens the recommended strategies with their details, so you can check size, minimum investment and manager before looking at returns." },
          { id: "3.4-b", title: "Read the Principal Officer column", body: "The Principal Officer is the person in charge of the strategy. This is the manager to contact with questions about how the strategy is run, and the name to check when a client asks who manages their money. A change of principal officer is a reason to look again, because the person in charge shapes how the strategy is run." },
          { id: "3.4-c", title: "Read a row from left to right", body: "STALLION ASSET CORE FUND, Stallion Asset Pvt Ltd, Equity, AUM Rs 10,673.62 Cr, Min Investment Rs 50,00,000, Inception 2018-10-22, Principal Officer AMIT MOHANLAL JESWANI, FH Score 94 / 100, FH Rating 5/5, FH Signal Buy. Check the minimum investment first for any client, then the score and signal, before you recommend it. Its inception in October 2018 means it has about 8 years of history to judge by 2026, and a longer track record shows how it behaved in good years and bad years." },
          { id: "3.4-d", title: "Click Clear filters to show the full list again", body: "This takes you back to all 1,851 strategies in the universe. Use it when you want to start a fresh search." },
        ],
      },
      {
        id: "3.5",
        number: "3.5",
        title: "Read the research note",
        steps: [
          { id: "3.5-a", title: "Read the note under UNDERSTANDING THE RESEARCH", body: "It reads: Returns, AUM and strategy details come from APMI disclosures. FH score and signal are recalculated against the benchmark you choose. Past performance is not a guide to future returns. Returns, AUM and strategy details come from APMI disclosures, which is the original source. FH score and signal are recalculated against the benchmark you choose, so changing the benchmark changes the score. Past performance is not a guide to future returns means good past returns do not promise good future returns, so never recommend a strategy on past returns alone." },
        ],
      },
    ],
  },
];
