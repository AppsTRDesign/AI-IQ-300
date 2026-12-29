"""What the MCP server says of a tool to other programs, where the app's own text is not enough for them.

The app's own models read the short descriptions at the tools and the app's prompt beside them. An outside program has
only the description: when to take this tool and not its neighbour, what it changes, what comes back. Used by
mcp_server.schemas(); the parameters are explained in the schema and not repeated here (Glama's report, 2026-12-29)."""
from __future__ import annotations

TEXTS = {
    "office": "Lead the user's virtual office: a team of named people (models with roles), their task board and their calendar.\n"
              "- team: who is there, with role and record. board: the tasks and the planned work, with their ids. Read these first.\n"
              "- meeting: the people discuss your text, each from its own role; you get what everybody said. For an open choice or when "
              "several roles' views matter, not for a plain job.\n"
              "- decide: keeps a decision and its reason in the team's memory.\n"
              "- add: puts a task on the board and returns its id. start / stop / done: change the state of that task.\n"
              "- schedule: work for a time or again and again; returns its id.\n"
              "- remove / unschedule: delete a task or planned work for good, with its chats and history.\n"
              "For one job split among models right now, without the office, use team.",
    "google": "Call any Google REST API with the user's connected account: Gmail, Drive, Calendar, Sheets, Docs. GET reads; POST, PUT, "
              "PATCH and DELETE change or delete the user's real data (a sent mail cannot be called back).\n"
              "Addresses: Gmail https://gmail.googleapis.com/gmail/v1/users/me/messages?q=..., Drive https://www.googleapis.com/drive/v3/files, "
              "Calendar https://www.googleapis.com/calendar/v3/calendars/primary/events, Sheets https://sheets.googleapis.com/v4/spreadsheets, "
              "Docs https://docs.googleapis.com/v1/documents. use_skill google lists every endpoint.\n"
              "You get Google's JSON (mails as readable text); long lists come in pages, go on with nextPageToken as pageToken in the url. "
              "A file's content needs save=, otherwise only its size is told. An error comes with Google's status and what to do. When no "
              "account is connected it says so: the user connects it in Settings > Connections. For public web pages use fetch_url.",
    "mcp": "Call a tool of another MCP server the user has connected to AI IQ 300 (GitHub, Notion, a database...). What the call reads, "
           "changes or deletes depends on that tool, so look at its description first: tool=\"list\" returns every tool of a server with its "
           "arguments. You get the server's own answer; an unknown server or tool name is answered with the names that exist, a missing "
           "argument with what is needed. For something one of the tools here does itself (files, web, browser) use that tool; "
           "mcp_search finds servers that are not connected yet.",
    "health_check": "Check whether AI IQ 300 and what it depends on work now. Use it when a call failed or a model does not answer, or before "
                    "long work. It asks each local model server for a sign of life (at most 3 seconds each) and reads the rest from the app: version, "
                    "access level, free disk space, providers with their used quota and cooldowns, model pool, connected MCP servers, "
                    "coding agents.\n"
                    "You get short lines of text; a part that is down is named with its reason and the check goes on. With fields only those "
                    "parts are checked and come as JSON. For the computer itself use system_info, to choose a model list_models.",
    "list_dir": "List the files and folders under a directory, with all subfolders. Use it to see what a project holds before you read or "
                "change something; to find text inside files use search_code, for the functions and classes of a file symbols.\n"
                "You get one path per line, written from the working folder so that it can go to read_file as it is; folders are marked. "
                "node_modules and .git are left out. At most 300 entries: the topmost come first and the folders that were cut are named, "
                "list those by their own path. A folder that does not exist is answered with what is there instead.",
    "browser_check": "Test one web page as its visitors see it: opens it in a separate browser (not the browser_ window, without its "
                     "sign-ins), and reports console and network errors, text or parts that are cut off or overlap at computer, tablet and "
                     "phone width, and what a vision model finds wrong in the picture.\n"
                     "Use it for one page that already runs, or an address the user names. For a whole site or app you built use "
                     "look_over, for a picture alone web_screenshot, for a page behind a sign-in browser_navigate and browser_screenshot.\n"
                     "You get a text report and the path of the screenshot, saved under screenshots/. The page itself is not changed. If it "
                     "does not open, the answer says why.",
    "browser_inspect": "Look behind the page in the current browser tab, as with a browser's developer tools. Use it when a page "
                       "misbehaves; for what is on the page use browser_snapshot or browser_find.\n"
                       "- console: the tab's messages, failed requests with their address.\n"
                       "- network: requests with id, method, status and address; request_id=r12 returns that answer's body.\n"
                       "- storage: names of the site's cookies, never their values (is the user signed in?).\n"
                       "- js: runs code in the page and returns its value as JSON. Meant for reading; code that changes the page does change it.\n"
                       "console and network return the latest 40 entries (limit up to 200), pattern keeps those with that text.",
    "browser_tabs": "List, open, switch or close the tabs of the browser window. Use it when a click opened a second tab or you work on "
                    "several pages at once; to open an address in the present tab use browser_navigate.\n"
                    "Without an action it lists. Every answer is the list of open tabs, one per line with id (t1, t2...) and address, * at the "
                    "active one; take the id for select and close from there. close without a tab closes the active one; what was typed "
                    "in it is lost. close_browser closes the window, the user's sign-ins stay.",
    "browser_scroll": "Scroll the page in the current browser tab. Give ref when you know which element you need: it is brought into view. Give "
                      "direction to move on through a long page or a list that loads more (at most 20 steps at once). browser_click and "
                      "browser_type scroll to their element by themselves, and browser_snapshot reads the parts out of view too.\n"
                      "You get the new position and the page's height, or a note that the end was reached or only an inner panel moved.",
    "browser_key": "Press keys in the current browser tab: one or more keys or combinations separated by spaces (Enter, Escape, Tab, "
                   "ArrowDown, ctrl+a). They go to the element that has the focus. Use it for shortcuts, menus and games; to write text into "
                   "a field use browser_type, for several steps in a row browser_batch.\n"
                   "hold=1500 keeps each key down for 1.5 seconds (a game: run while ArrowRight is held). Returns the page after it.",
    "browser_navigate": "Open an address in the browser window, or go back, forward or reload. Use it for pages you want to work on: click, "
                        "fill in, or read behind the user's sign-in, which this browser keeps. To only read a public page fetch_url is faster; "
                        "to test one page use browser_check.\n"
                        "url is http(s) or an .html file of the working folder. Returns the page as an accessibility tree with refs ([e12]) for the "
                        "other browser_ tools. device gives the tab the width of that screen and stays until another one is given.",
    "browser_wait": "Wait in the current browser tab until something has happened: a text appears or disappears, an element reaches a state, "
                    "the address changes, the page has loaded. Use it after a step whose result comes late (saving, a search, a redirect); "
                    "clicks and navigation already wait for the page, so it is not needed after each of them. To look for an element that is "
                    "there now use browser_find.\n"
                    "Give one condition; ms alone is a plain pause. It ends as soon as the condition is met, at the latest after timeout "
                    "(default 15, at most 60 seconds), and at once on a page that stays blank with errors.",
    "browser_screenshot": "Save a picture of the current browser tab as it is now, with sign-ins, typed text and open menus. For a public page "
                          "that needs no steps before it use web_screenshot; to read or click use browser_snapshot, which costs less.\n"
                          "ref or selector takes one element, full_page the whole length. Returns the path of the file, its size and, when a "
                          "vision model is set up, what it sees. A page must be open.",
    "browser_snapshot": "Read the current browser tab as an accessibility tree: roles, names, values and states, with refs ([e12]) for the other "
                        "browser_ tools. Changes nothing on the page. Read once, plan the whole flow and run it with browser_batch: every "
                        "action already returns the page after it, so a new snapshot is needed only when the page changed by itself. On a big "
                        "page browser_find is quicker, or ref for one part of it.",
    "software_info": "What is installed on this computer and connected to the app: command line tools and their versions (node, git, php, "
                     "java, docker, ffmpeg...), shells, Python and npm packages, MCP servers, search and media services, skills, agents, "
                     "model providers, and the working folder's dependency files.\n"
                     "Use it before you install something or rely on a program. For the processor, memory and disks use hardware_info, for "
                     "Android and iPhone tools mobile_info, for whether a service works now health_check.\n"
                     "Python packages and MCP tools come as numbers; query lists the matching ones in full. fields asks for a few parts only, "
                     "which is faster than the whole inventory.",
    "app_settings": "Read the user's own settings in AI IQ 300 that matter for the work: language and standing rules, access level, working "
                    "folder, main model and model pool, coding agents, services for search, images, video and voices, connected MCP servers, "
                    "limits. Read it once before larger work and go by it; again only when the user changed something.\n"
                    "Returns lines of text. Keys and passwords are never in it, and nothing can be changed from here. For whether a "
                    "service works now use health_check.",
    "inspect_media": "See and hear a media file, also when you cannot see images yourself: image, video, audio, PDF, Word or PowerPoint. Use it "
                     "before you describe, edit or judge one. For the full text of a document use read_document.\n"
                     "You get its facts (size, duration, codecs, EXIF, colours, sharpness, faces), the text in it (OCR), a description by a "
                     "vision model and speech as text. A video is judged by numbered key frames at its scene changes, a PDF or Office file "
                     "by a picture of its first pages. question points the description at one thing; transcript=false skips the speech. "
                     "Your files stay as they are.",
    "doc_template": "Look at, make and delete document templates: complete designs for make_doc with layout, fonts, margins, letterhead and "
                    "colours. To write a document with one use make_doc template=<id>.\n"
                    "- list: all templates with their ids.\n"
                    "- To copy the look of the user's own file: inspect it with reference (gives palette, fonts, every line's position in mm and "
                    "logo crops in template_ref/), create the template with the options that reproduce it, preview it and compare; "
                    "create again under the same id replaces it. Ask for a reference file if none is attached.\n"
                    "- preview: writes a sample page as a picture.\n"
                    "- delete: removes a template the user made for good; built-in ones cannot be deleted.",
    "wsl_env": "Run PHP sites on this Windows computer in WSL2, with Apache, PHP 8, MySQL/MariaDB, phpMyAdmin and Composer: PHP, Laravel, "
               "WordPress. For Node or Python servers use start.\n"
               "- status: addresses, database user and password, rules. Call it first.\n"
               "- setup: installs what is missing, once. start / stop: Apache and MySQL; sites and data stay.\n"
               "- site: serves the folder in path and returns its address; it stays until unsite. copy=true serves a faster copy.\n"
               "- unsite: ends the site called name and deletes its copy in Linux, not the project folder.\n"
               "- db: creates the database called name if it is missing, returns the connection data.\n"
               "- sql: runs your SQL, or the file in path, on db as it is; DROP and DELETE cannot be undone.\n"
               "- run: a bash command in cwd, returns exit code and output.\n"
               "- test: PHP syntax, PHPUnit and page errors of a path, site or url. logs: the end of the Apache and MySQL logs.",
    "mobile_env": "Set up and drive the Android emulator, the iPhone simulator (platform=ios, only on a Mac with Xcode) and Maestro UI tests. "
                  "An Android project is built with run (gradlew assembleDebug). Web-based apps are tested faster with the browser_ tools. Only to "
                  "see what is installed: mobile_info.\n"
                  "- status: every path (SDK, Java, gradle, adb), versions and rules. Call it first, no disk search is needed.\n"
                  "- Installs into the app's own folder, no admin rights: setup (SDK, emulator, Maestro), java (JDK 17), sdk "
                  "args=\"platforms;android-36\".\n"
                  "- Device: start boots the emulator, ready checks it, install path=app.apk, launch package=, screenshot path=, adb args=. Name "
                  "serial or avd when several devices run.\n"
                  "- UI test: flow path=flow.yaml (Maestro: 'appId: PACKAGE', a line '---', then one step per line: - launchApp, - tapOn: "
                  "\"TEXT\" or {id: \"VIEW_ID\"}, - inputText: \"...\", - assertVisible: \".*PART.*\", - back, - takeScreenshot: shots/NAME). "
                  "calculator_check package= tries a calculator's buttons (btn_*, display) and keys.\n"
                  "- Writes into the project: scaffold ui=xml|compose, wrapper path=PROJECT gradle_version=8.13, generate_icons "
                  "source=icon.svg. preflight only checks version locks, open_studio opens the project for the user.\n"
                  "- platform=ios: status, start, build and test (scheme=), install path=X.app, launch package=<bundle id>, screenshot, flow.",
    "start": "Start a program that keeps running in the background: a development server, a watcher, a long download or build. For a command "
             "that ends by itself within minutes use run, which waits and returns its output.\n"
             "Returns as soon as the program says it is ready, or ends, with its process id and first output. Follow it with process id=, end "
             "it with stop id=. Give command for a line a shell reads (pipes, &&), argv for a program with exact arguments. notify is for "
             "jobs that end, lifetime=session for a server the user wants to keep.",
    "social": "Read and publish on the user's social media: YouTube, TikTok, Instagram, X, LinkedIn, through the accounts signed in here.\n"
              "- accounts: who is signed in; call it first. connect: opens the sign-in window, the user signs in.\n"
              "- profile, posts: followers, views and likes of an account; without account the user's own. compare: 2-8 accounts in one table.\n"
              "- search: posts, on LinkedIn also people, companies and jobs. read: one address, or the user's own comments, messages and "
              "notifications. analytics: the user's own statistics.\n"
              "- publish: a post or video, seen by others at once; the user approves it first, submit=false leaves the last button to them.\n"
              "Answers are text with names, addresses and figures as the site shows them; a figure the site hides is missing. save also writes "
              "them to a file. For pages of other sites use fetch_url.",
    "web_screenshot": "Save a picture of a public web page or an .html file of the working folder, taken with a real browser, at the size of a "
                      "computer, laptop, tablet or phone. An .svg becomes a PNG of the drawing. Returns the path, with the page's JavaScript errors "
                      "and broken images.\n"
                      "For a check of what is wrong on a page use browser_check, for a page after a sign-in or clicks browser_screenshot. "
                      "Documents: read_document (text) or inspect_media (look).",
}
