Kits plugins for Claude Code and Codex - version {{VERSION}}
Made and Developed by Dr. Refaat and Dr. Khaled.

===== بالعربي =====

إيه ده؟
19 plugin لـ Claude Code و Codex: كل واحد طريقة شغل (بحث، مراجعة كود، فحص أمان، تقليل تكلفة، ...)
Claude بيسطّبها في مشروعك بعد ما يسألك ويوريك التصميم، وما بيغيّرش حاجة قبل موافقتك.

محتاج إيه؟
- Claude Code متسطّب وحساب Claude (Pro أو Max أو Team، أو مفتاح API)،
  أو Codex متسطّب وحساب OpenAI.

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
- ممكن تسطّبهم على الاتنين، كل واحد في فولدره ومش بيأثر على التاني.

الـ plugins بتتنسخ في: %LOCALAPPDATA%\kits-marketplace
ما فيش أي حاجة بتتبعت لبرة جهازك.

===== English =====

19 plugins for Claude Code and Codex, each a way of working the AI installs into your project after an interview and a
design you approve. Nothing in your project changes before your yes.

Needs: Claude Code and a Claude account (Pro, Max, Team, or an API key), or Codex and an OpenAI account.

Install: extract the whole zip, double-click install.bat, start a new Claude Code session, try /harness-kit:install.
Remove: double-click uninstall.bat. Files go to %LOCALAPPDATA%\kits-marketplace.
Codex: install-codex.bat / uninstall-codex.bat (files go to %LOCALAPPDATA%\kits-marketplace-codex); start a new
Codex session and ask in plain words, e.g. "set up the harness kit in this project". Both tools can be installed.

Plugins in this package:
{{PLUGINS}}
