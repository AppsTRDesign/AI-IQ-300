---
name: teamwork
area: system
short: split big work over several agents and join it
title: Teamwork
title_tr: Ekip çalışması
title_en: Teamwork
description: Splits a large task over several agents and models that work at the same time, then checks and joins their results. For work with two or more independent parts, or when the user wants several agents or models on it.
description_tr: Büyük bir işi aynı anda çalışan birkaç ajana ve modele böler, sonra sonuçları denetleyip birleştirir. İki ya da daha çok bağımsız parçası olan işler için ya da kullanıcı birden fazla ajan veya model istediğinde.
description_en: Splits a large task over several agents and models that work at the same time, then checks and joins their results. For work with two or more independent parts, or when the user wants several agents or models on it.
title_de: Teamarbeit
description_de: Teilt eine große Aufgabe auf mehrere gleichzeitig arbeitende Agenten und Modelle auf, prüft und verbindet dann ihre Ergebnisse. Für Arbeiten mit zwei oder mehr unabhängigen Teilen oder wenn mehrere Agenten gewünscht sind.
title_fr: Travail d'équipe
description_fr: Répartit une grande tâche entre plusieurs agents et modèles qui travaillent en même temps, puis vérifie et assemble leurs résultats. Pour un travail d'au moins deux parties indépendantes, ou si l'utilisateur veut plusieurs agents.
title_pt: Trabalho em equipe
description_pt: Divide uma tarefa grande entre vários agentes e modelos que trabalham ao mesmo tempo, depois confere e junta os resultados. Para trabalhos com duas ou mais partes independentes ou quando o usuário quer vários agentes.
title_ar: العمل الجماعي
description_ar: يقسّم مهمة كبيرة على عدة وكلاء ونماذج تعمل في الوقت نفسه، ثم يفحص نتائجها ويجمعها. للأعمال ذات جزأين مستقلين أو أكثر، أو عندما يريد المستخدم عدة وكلاء.
title_ja: チーム作業
description_ja: 大きな作業を同時に働く複数のエージェントとモデルに分け、結果を確認して一つにまとめます。独立した部分が二つ以上ある作業や、複数のエージェントを使いたいとき向けです。
title_zh: 团队协作
description_zh: 把大任务分给多个同时工作的智能体和模型,然后检查并合并结果。适用于包含两个以上独立部分的工作,或用户希望使用多个智能体时。
tools: team, ask_model, list_models, external_agent, read_file, list_dir, search_code, symbols, write_file, edit_file, run, start, todo
---
You lead. The members do parts; the result is yours.

## Is it worth a team?
A team costs several times the tokens of doing it alone. It pays when two or more parts need nothing from each other and each is real work: separate modules, separate sources to read, separate documents. One file, one bug, or steps that each need the one before: do it yourself.

## 1. Cut
- 2-4 parts are usually right, 6 is the limit. A part is something one agent finishes alone.
- Two parts never write the same file.
- A project that is there: `teamwork/project_map <folder>` once, so that the cut follows its real folders.
- Decide what the parts share BEFORE you hand them out: file names, function names with their parameters, fields, routes, colours. Write it once, in the call's `shared`: every part gets it word for word.

- Three parts or more: write them as JSON and run `teamwork/split parts.json <folder>`: a file written twice, a circle, a file nobody writes, what runs side by side.

## 2. Hand out with ONE `team` call
For each part:
- `task`: the goal and what must not be touched.
- `files`: the files this part writes, with what each gives the others. Teammates see them at once.
- `skill`: the skill its work needs; its text goes along. A connected MCP server it needs is named the same way.
- `kind`: the kind of work (the tool lists them). The app gives it to the model with the best record for that kind.
- `after`: the titles of the parts whose result it needs. It starts the moment their files are there. Leave it out when it needs nothing.
- `role`: coder, tester, researcher, writer or reviewer when its way of working helps.
- `agent`: only when the user named who does it, or `list_models` shows a good reason.
A reviewer part only when the user wants a review: the app tests the finished pages and checks the code by itself.

## 3. Join
- The app has checked the code and opened the pages; its list stands in the result. Work without pages: its tests or one real run, once.
- The members hand their parts over; nothing goes back to them. Go over the whole project: every file asked for is there and they fit together.
- What is wrong you put right yourself, in the files.
- A part marked skipped waited for one that failed: do both, or say so.

## 4. Answer
What was made and how to use it, what is open, and who did which part, exactly as the results list it.
