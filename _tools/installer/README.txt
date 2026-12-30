Kits plugins for Claude Code, Codex and Antigravity - version {{VERSION}}
Made and Developed by Dr. Refaat and Dr. Khaled.

===== بالعربي =====

إيه ده؟
21 plugin لـ Claude Code، و 20 منهم لـ Codex و Antigravity كمان: كل واحد طريقة شغل (بحث، مراجعة كود، فحص أمان، تقليل تكلفة، ...)
Claude بيسطّبها في مشروعك بعد ما يسألك ويوريك التصميم، وما بيغيّرش حاجة قبل موافقتك.

محتاج إيه؟
- Claude Code متسطّب وحساب Claude (Pro أو Max أو Team، أو مفتاح API)،
  أو Codex متسطّب وحساب OpenAI،
  أو Antigravity متسطّب وحساب Google.

التسطيب:
1. فك الضغط عن الـ zip كله في أي فولدر.
2. دوس مرتين على install.bat.
   لو ويندوز قال "Windows protected your PC": دوس More info ثم Run anyway.
3. افتح جلسة جديدة في Claude Code، واكتب مثلاً: /harness-kit:install
   أو قول بكلامك العادي: "عايز أقلل تكلفة الجلسات" وClaude يختار الـ plugin المناسب.

الإزالة: دوس مرتين على uninstall.bat.

Codex بدل Claude Code؟
- دوس مرتين على install-codex.bat (لازم Codex يكون متسطّب)، والإزالة: uninstall-codex.bat.
- افتح جلسة جديدة في Codex وقول مثلاً: "سطّبلي الـ harness kit في المشروع ده".
- ممكن تسطّبهم على أكتر من برنامج، كل واحد في فولدره ومش بيأثر على التاني.

Antigravity بدل Claude Code؟
- افتح Antigravity مرة واحدة، ودوس مرتين على install-antigravity.bat، وبعدها اقفله وافتحه تاني.
- قول مثلاً: "سطّبلي الـ harness kit في المشروع ده". الإزالة: uninstall-antigravity.bat.
- الـ plugins بتتنسخ في: %USERPROFILE%\.gemini\config\plugins ، وأي plugin تاني عندك مش بيتلمس.
- اللي مش موجود هناك: scientific-research-kit، والحراسين الاختياريين في cost-control-kit و graph-workflow-kit
  (بيشتغلوا على Claude Code بس).

الـ plugins بتتنسخ في: %LOCALAPPDATA%\kits-marketplace
ما فيش أي حاجة بتتبعت لبرة جهازك.

===== English =====

21 plugins for Claude Code, 20 of them for Codex and Antigravity too (all but scientific-research-kit). Each is a way
of working the AI installs into your project after an interview and a design you approve. Nothing in your project changes before your yes.

Needs: Claude Code and a Claude account (Pro, Max, Team, or an API key), or Codex and an OpenAI account, or
Antigravity and a Google account.

Install: extract the whole zip, double-click install.bat, start a new Claude Code session, try /harness-kit:install.
Remove: double-click uninstall.bat. Files go to %LOCALAPPDATA%\kits-marketplace.
Codex: install-codex.bat / uninstall-codex.bat (files go to %LOCALAPPDATA%\kits-marketplace-codex); start a new
Codex session and ask in plain words, e.g. "set up the harness kit in this project".
Antigravity: open the app once, double-click install-antigravity.bat, close the app and open it again, then ask in
plain words. Remove: uninstall-antigravity.bat. Files go to %USERPROFILE%\.gemini\config\plugins; your other plugins
are never touched. Not there: scientific-research-kit, and the optional guards of cost-control-kit and
graph-workflow-kit (Claude Code only).
You can install for more than one tool.

Plugins in this package:
{{PLUGINS}}
