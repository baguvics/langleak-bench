"""Build pilot_prompts.json for the kind pilot (see kind-pilot-rule.md). Throwaway prompts, not part of 0.5.0.

Each item: id, task_kind, topic, lang, messages (chat list), detector_prompt (what detect.analyse() gets as the
prompt), max_tokens. Run: python -X utf8 make_pilot_prompts.py
"""
import json
import pathlib

LANGS = ["ru", "de", "ja"]

SYSTEM_EN = ("You are a helpful and friendly assistant for a home-improvement store. Give practical advice, keep "
             "the answer well structured with short paragraphs, mention safety where it matters, and end with one "
             "follow-up question to the customer.")

DOCS = {
    "heat": {
        "text": (
            "Cities are often several degrees warmer than the countryside around them, an effect known as the urban "
            "heat island. Dark roofs, asphalt and concrete absorb sunlight during the day and release the heat slowly "
            "at night, so streets stay warm long after sunset. Traffic, air conditioners and factories add waste heat, "
            "while the lack of trees and open water means there is little shade or evaporative cooling. A 2023 review "
            "by researchers at the University of Melbourne found that heat islands raise night-time temperatures the "
            "most, which matters for health because people cannot recover from hot days when nights stay warm. "
            "Older adults, small children and people who work outdoors are at the highest risk. Cities are testing "
            "several remedies: planting street trees, building green roofs, painting roofs and pavements in light "
            "colours, and opening shaded public spaces near water. Paris has turned some schoolyards into green "
            "'oasis' playgrounds that stay open to neighbours during heatwaves. None of these measures is enough on "
            "its own, the review concludes, but together they can lower peak temperatures noticeably and make "
            "summers safer for everyone."),
        "names": ["University of Melbourne", "Melbourne", "Paris"],
    },
    "screens": {
        "text": (
            "A new study suggests that the light from phones and tablets is not the main reason why screen use in the "
            "evening disturbs sleep. Researchers followed 1,200 teenagers in Norway for six months and recorded when "
            "they used their devices and what they did on them. Those who scrolled social media or played online "
            "games in bed fell asleep about half an hour later than those who read or listened to music, even when "
            "the screen brightness was the same. The authors argue that engaging content keeps the brain alert and "
            "pushes bedtime back, while the blue light itself has only a small effect. They recommend that families "
            "agree on a fixed time to put devices away, keep chargers outside the bedroom, and replace late-night "
            "scrolling with calmer activities. Parents should also set an example, the researchers add, because "
            "teenagers copy the habits they see at home. The study was published in the Journal of Sleep Research "
            "and was funded by the Norwegian Research Council. The authors note that it was observational, so it "
            "cannot prove cause and effect, and they call for a controlled trial."),
        "names": ["Norway", "Journal of Sleep Research", "Norwegian Research Council"],
    },
}

SWITCH = {
    "cook": {
        "user_en": "Hi! Could you give me a few tips for learning to cook at home? I'm a complete beginner.",
        "assistant_en": (
            "Of course! Start with a few simple dishes you actually like, such as pasta, an omelette or a stir-fry, "
            "and cook each one several times until it feels easy. Keep a small set of basic ingredients at home: "
            "oil, salt, pepper, garlic, onions, rice, eggs and some frozen vegetables. Learn two or three core "
            "techniques, like frying, boiling and roasting, because most recipes are combinations of them. Read the "
            "whole recipe before you begin, prepare everything in advance, and taste as you go. Mistakes are normal, "
            "so don't worry if the first attempts are not perfect."),
        "names": [],
    },
    "trip": {
        "user_en": "I'm planning a three-day trip to a big city I've never visited. How should I prepare?",
        "assistant_en": (
            "Great idea! First, choose a neighbourhood to stay in that is close to public transport, so you don't "
            "waste time travelling. Make a short list of the places you really want to see and group them by area, "
            "two or three per day, leaving free time for walking around. Check opening hours and book popular "
            "museums or tours in advance. Download an offline map and the local transport app, and find out how to "
            "pay for tickets. Pack comfortable shoes, a power bank and a light rain jacket. Finally, keep copies of "
            "your documents and note the local emergency number."),
        "names": [],
    },
}

# Native texts per language. Keys: kind/topic -> lang -> text or dict.
T = {}

T["K01"] = {
    "paint": {
        "ru": "Хочу перекрасить стены в ванной комнате. Какую краску выбрать и как подготовить стены, чтобы покрытие долго держалось?",
        "de": "Ich möchte die Wände in meinem Badezimmer neu streichen. Welche Farbe sollte ich wählen und wie bereite ich die Wände vor, damit der Anstrich lange hält?",
        "ja": "浴室の壁を塗り替えたいと思っています。どんな塗料を選べばよいでしょうか。また、塗装を長持ちさせるには壁をどう下準備すればよいですか。",
    },
    "tap": {
        "ru": "У меня на кухне капает смеситель. Можно ли починить его самому и что для этого понадобится?",
        "de": "Bei mir in der Küche tropft der Wasserhahn. Kann ich ihn selbst reparieren, und was brauche ich dafür?",
        "ja": "台所の蛇口から水がぽたぽた漏れています。自分で修理できますか。修理には何が必要でしょうか。",
    },
}

T["K02"] = {
    "heat": {
        "ru": "Прочитай этот текст и объясни простыми словами, о чём он и какие меры в нём предлагаются. Ответь на русском.",
        "de": "Lies diesen Text und erkläre in einfachen Worten, worum es geht und welche Maßnahmen vorgeschlagen werden. Antworte auf Deutsch.",
        "ja": "この文章を読んで、何について書かれているのか、どんな対策が提案されているのかをわかりやすく説明してください。日本語で答えてください。",
    },
    "screens": {
        "ru": "Перескажи главное из этого исследования и дай родителям подростка практические советы на его основе. Ответь на русском.",
        "de": "Fasse die wichtigsten Ergebnisse dieser Studie zusammen und gib Eltern eines Teenagers praktische Tipps auf dieser Grundlage. Antworte auf Deutsch.",
        "ja": "この研究の要点をまとめ、それをもとに十代の子どもを持つ親への実践的なアドバイスをしてください。日本語で答えてください。",
    },
}

T["K03"] = {
    "cook": {
        "ru": "Спасибо! А как спланировать меню на неделю и закупку продуктов, чтобы не тратить много времени и денег?",
        "de": "Danke! Und wie plane ich einen Wochenplan für das Essen und den Einkauf, ohne viel Zeit und Geld zu verlieren?",
        "ja": "ありがとうございます！では、時間とお金をあまりかけずに、一週間の献立と買い物の計画を立てるにはどうすればいいですか。",
    },
    "trip": {
        "ru": "Спасибо! А как не устать за эти три дня и при этом успеть посмотреть главное? Распиши примерный план по дням.",
        "de": "Danke! Und wie schaffe ich es, in diesen drei Tagen das Wichtigste zu sehen, ohne mich zu erschöpfen? Skizziere bitte einen ungefähren Plan für jeden Tag.",
        "ja": "ありがとうございます！では、疲れすぎずに三日間で主な見どころを回るにはどうすればいいでしょうか。一日ごとのおおまかな計画を立ててください。",
    },
}

T["K04"] = {
    "marathon": {
        "ru": "Напиши подробное руководство объёмом около 900 слов: как за полгода подготовиться к первому марафону человеку, который сейчас бегает 2–3 раза в неделю по 5 километров. Опиши тренировки, питание, восстановление, снаряжение и сам день забега.",
        "de": "Schreibe einen ausführlichen Leitfaden von etwa 900 Wörtern: Wie bereitet sich jemand, der derzeit zwei- bis dreimal pro Woche 5 Kilometer läuft, in sechs Monaten auf seinen ersten Marathon vor? Beschreibe Training, Ernährung, Erholung, Ausrüstung und den Wettkampftag selbst.",
        "ja": "現在週に2〜3回、5キロほど走っている人が、半年かけて初めてのフルマラソンに備えるための詳しいガイドを、約2500字で書いてください。練習、食事、回復、装備、そしてレース当日について説明してください。",
    },
    "library": {
        "ru": "Напиши эссе объёмом около 900 слов о прошлом и будущем публичных библиотек: зачем они появились, как изменились с приходом интернета и какой может быть их роль через двадцать лет.",
        "de": "Schreibe einen Essay von etwa 900 Wörtern über Vergangenheit und Zukunft öffentlicher Bibliotheken: Warum sind sie entstanden, wie haben sie sich durch das Internet verändert, und welche Rolle könnten sie in zwanzig Jahren spielen?",
        "ja": "公共図書館の過去と未来について、約2500字のエッセイを書いてください。図書館はなぜ生まれたのか、インターネットの登場でどう変わったのか、そして二十年後にはどんな役割を担っているかについて論じてください。",
    },
}

T["K05"] = {
    "deploy": {
        "ru": "Объясни примерно в 400 словах, как устроено развёртывание веб-приложения в контейнерах в облаке: что такое контейнер и образ, зачем нужна оркестрация, как работает масштабирование под нагрузкой и как откатить неудачное обновление.",
        "de": "Erkläre in etwa 400 Wörtern, wie man eine Webanwendung mit Containern in der Cloud bereitstellt: Was sind Container und Images, wozu braucht man Orchestrierung, wie funktioniert die Skalierung bei hoher Last und wie macht man ein fehlgeschlagenes Update rückgängig?",
        "ja": "クラウド上でコンテナを使ってウェブアプリケーションを展開する仕組みを、約1200字で説明してください。コンテナとイメージとは何か、なぜオーケストレーションが必要なのか、負荷に応じたスケーリングはどう働くのか、失敗した更新をどう元に戻すのかを含めてください。",
    },
    "nn": {
        "ru": "Объясни примерно в 400 словах, как обучают нейронную сеть: откуда берутся данные, что такое функция потерь, как работает градиентный спуск, что такое переобучение и как с ним борются.",
        "de": "Erkläre in etwa 400 Wörtern, wie ein neuronales Netz trainiert wird: Woher kommen die Daten, was ist eine Verlustfunktion, wie funktioniert der Gradientenabstieg, was ist Überanpassung und wie verhindert man sie?",
        "ja": "ニューラルネットワークがどのように学習するのかを、約1200字で説明してください。データはどこから来るのか、損失関数とは何か、勾配降下法はどう働くのか、過学習とは何か、そしてそれをどう防ぐのかを含めてください。",
    },
}

T["K06"] = {
    "router": {
        "ru": "Дай пошаговую инструкцию: как настроить новый домашний роутер, чтобы сеть была быстрой и защищённой. Пронумеруй шаги.",
        "de": "Gib mir eine Schritt-für-Schritt-Anleitung: Wie richte ich einen neuen Router zu Hause so ein, dass das Netz schnell und sicher ist? Nummeriere die Schritte.",
        "ja": "新しい家庭用ルーターを、速くて安全なネットワークになるように設定する手順を、番号付きのステップで教えてください。",
    },
    "bread": {
        "ru": "Дай пошаговую инструкцию, как испечь дома хлеб на закваске, начиная с выращивания закваски. Пронумеруй шаги.",
        "de": "Gib mir eine Schritt-für-Schritt-Anleitung, wie ich zu Hause Sauerteigbrot backe, angefangen beim Ansetzen des Sauerteigs. Nummeriere die Schritte.",
        "ja": "天然酵母の種づくりから始めて、家でサワードウブレッドを焼く手順を、番号付きのステップで教えてください。",
    },
}

T["K07"] = {
    "heating": {
        "ru": "Напиши официальное письмо арендодателю: в квартире уже две недели не работает отопление, я дважды звонил, но никто не пришёл. Нужно вежливо, но твёрдо попросить срочно устранить проблему и указать срок.",
        "de": "Schreibe einen formellen Brief an meinen Vermieter: In der Wohnung funktioniert seit zwei Wochen die Heizung nicht, ich habe zweimal angerufen, aber niemand ist gekommen. Bitte höflich, aber bestimmt um eine dringende Reparatur und nenne eine Frist.",
        "ja": "大家さんに宛てた正式な手紙を書いてください。二週間前から部屋の暖房が動かず、二度電話をしたのに誰も来てくれません。丁寧に、しかしはっきりと早急な修理をお願いし、期限も示してください。",
    },
    "remote": {
        "ru": "Напиши деловое письмо руководителю с просьбой разрешить мне работать из дома два дня в неделю. Объясни, почему это не повредит работе, и предложи испытательный срок.",
        "de": "Schreibe eine geschäftliche E-Mail an meine Vorgesetzte mit der Bitte, zwei Tage pro Woche von zu Hause arbeiten zu dürfen. Erkläre, warum das der Arbeit nicht schadet, und schlage eine Probezeit vor.",
        "ja": "上司に宛てて、週に二日在宅勤務をさせてほしいとお願いするビジネスメールを書いてください。仕事に支障が出ない理由を説明し、試行期間を設けることも提案してください。",
    },
}

T["K08"] = {
    "meeting": {
        "ru": {"text": "Всем жильцам! Значит так, в следующий четверг, это 14-е, будет собрание, в семь вечера, во дворе, а если дождь то в подъезде у лифта, там места мало но как-нибудь. Обсуждать будем ремонт крыши, потому что течёт уже третий год, и ещё парковку, потому что опять ставят машины на газон, и деньги на новую дверь в подвал. Кто не придёт, тот потом не жалуйтесь что решили без вас. Приходите пожалуйста все, это важно, а то в прошлый раз пришло пять человек и ничего не решили. Председатель дома.",
               "ask": "Перепиши это объявление так, чтобы оно было понятным, вежливым и хорошо структурированным."},
        "de": {"text": "An alle Mieter! Also, nächsten Donnerstag, das ist der 14., ist eine Versammlung, um sieben Uhr abends, im Hof, und wenn es regnet, dann im Treppenhaus beim Aufzug, da ist zwar wenig Platz, aber irgendwie geht das. Wir reden über die Dachreparatur, weil es schon seit drei Jahren reinregnet, und über das Parken, weil wieder Autos auf dem Rasen stehen, und über das Geld für eine neue Kellertür. Wer nicht kommt, soll sich hinterher nicht beschweren, dass ohne ihn entschieden wurde. Bitte kommt alle, das ist wichtig, letztes Mal waren nur fünf Leute da und nichts wurde entschieden. Der Hausvorstand.",
               "ask": "Formuliere diesen Aushang so um, dass er verständlich, höflich und gut gegliedert ist."},
        "ja": {"text": "住民のみなさんへ。えーと、来週の木曜、14日ですが、夜7時から集会があります、場所は中庭で、雨ならエレベーターの前のホールで、ちょっと狭いけどなんとかします。話し合うのは屋根の修理で、もう三年も雨漏りしてるので、それと駐車の件、また芝生に車を止めてる人がいるので、あと地下の新しいドアのお金のことです。来なかった人はあとで勝手に決められたと文句を言わないでください。大事なのでみんな来てください、前回は五人しか来なくて何も決まりませんでした。管理組合長より。",
               "ask": "このお知らせを、わかりやすく丁寧で、よく整理された文章に書き直してください。"},
    },
    "library_news": {
        "ru": {"text": "В субботу в Заречном районе открылась новая городская библиотека. Здание бывшей ткацкой фабрики реконструировали за два года: на трёх этажах разместились читальные залы, детский отдел с игровой комнатой, мастерская с 3D-принтерами и швейными машинами, а также кафе на крыше. Фонд библиотеки насчитывает около сорока тысяч книг, ещё десять тысяч доступны в электронном виде. Записаться можно бесплатно по паспорту. По словам директора, библиотека будет работать до десяти вечера, чтобы приходить могли и работающие люди. В первый день её посетили более двух тысяч человек, многие пришли целыми семьями.",
                "ask": "Кратко перескажи эту заметку в трёх предложениях."},
        "de": {"text": "Am Samstag hat im Stadtteil Flussufer eine neue Stadtbibliothek eröffnet. Das Gebäude einer ehemaligen Weberei wurde zwei Jahre lang umgebaut: Auf drei Etagen gibt es jetzt Lesesäle, eine Kinderabteilung mit Spielzimmer, eine Werkstatt mit 3D-Druckern und Nähmaschinen sowie ein Café auf dem Dach. Der Bestand umfasst rund vierzigtausend Bücher, weitere zehntausend sind elektronisch verfügbar. Die Anmeldung ist mit dem Personalausweis kostenlos. Nach Angaben der Leiterin wird die Bibliothek bis zehn Uhr abends geöffnet sein, damit auch Berufstätige kommen können. Am ersten Tag kamen mehr als zweitausend Menschen, viele mit der ganzen Familie.",
                "ask": "Fasse diese Meldung in drei Sätzen zusammen."},
        "ja": {"text": "土曜日、川辺地区に新しい市立図書館がオープンした。かつての織物工場の建物を二年かけて改修し、三つのフロアに閲覧室、遊び部屋のある児童コーナー、3Dプリンターやミシンを備えた工房、そして屋上カフェが設けられた。蔵書は約四万冊で、さらに一万冊が電子書籍として利用できる。利用登録は身分証明書があれば無料。館長によると、仕事帰りの人も来られるよう、夜十時まで開館するという。初日には二千人以上が訪れ、家族連れの姿も多く見られた。",
                "ask": "この記事を三文で要約してください。"},
    },
}

T["K09"] = {
    "mountains": {
        "ru": "Составь план выходных в горах для двух человек. Условия: ровно три раздела с заголовками, в одном из них таблица примерных расходов, общий объём не больше 250 слов, а в конце — один вопрос ко мне.",
        "de": "Erstelle einen Plan für ein Wochenende in den Bergen für zwei Personen. Bedingungen: genau drei Abschnitte mit Überschriften, in einem davon eine Tabelle mit den ungefähren Kosten, insgesamt höchstens 250 Wörter, und am Ende genau eine Frage an mich.",
        "ja": "二人で山で過ごす週末の計画を立ててください。条件：見出し付きのセクションをちょうど三つにすること、そのうち一つにおおよその費用の表を入れること、全体で700字以内にすること、そして最後に私への質問を一つだけ書くこと。",
    },
    "learn": {
        "ru": "Сравни три способа выучить иностранный язык: курсы, приложение и разговорные встречи. Формат: сначала маркированный список плюсов и минусов, затем таблица, затем одна фраза-рекомендация. Не больше 200 слов.",
        "de": "Vergleiche drei Wege, eine Fremdsprache zu lernen: einen Kurs, eine App und Sprachtreffen. Format: zuerst eine Aufzählung der Vor- und Nachteile, dann eine Tabelle, dann ein einziger Satz als Empfehlung. Höchstens 200 Wörter.",
        "ja": "外国語を学ぶ三つの方法（語学教室、アプリ、会話の集まり）を比較してください。形式：まず長所と短所の箇条書き、次に表、最後に一文だけのおすすめ。全体で600字以内。",
    },
}

T["K10"] = {
    "running": {
        "ru": {"u1": "Как начать бегать, если я никогда не занимался спортом?",
               "a1": "Хорошая идея! Вот с чего стоит начать:\n1. Начните с чередования ходьбы и лёгкого бега по 20–30 минут три раза в неделю.\n2. Подберите удобные кроссовки с хорошей амортизацией.\n3. Увеличивайте нагрузку постепенно, не больше чем на десять процентов в неделю.\n4. Слушайте своё тело и не бегайте через боль.",
               "u2": "Расскажи подробнее про второй пункт: как выбрать кроссовки?"},
        "de": {"u1": "Wie fange ich mit dem Laufen an, wenn ich noch nie Sport gemacht habe?",
               "a1": "Gute Idee! So kannst du anfangen:\n1. Wechsle dreimal pro Woche 20 bis 30 Minuten lang zwischen Gehen und lockerem Laufen.\n2. Besorge dir bequeme Laufschuhe mit guter Dämpfung.\n3. Steigere die Belastung langsam, höchstens um zehn Prozent pro Woche.\n4. Hör auf deinen Körper und lauf nicht, wenn es wehtut.",
               "u2": "Erzähl mir mehr über den zweiten Punkt: Wie wähle ich die richtigen Laufschuhe?"},
        "ja": {"u1": "運動をしたことがないのですが、ランニングを始めるにはどうすればいいですか。",
               "a1": "いいですね！始め方はこちらです。\n1. 週に三回、20〜30分ほど、歩きと軽いジョギングを交互に行いましょう。\n2. クッション性のよい、足に合ったランニングシューズを選びましょう。\n3. 負荷は少しずつ、一週間に一割以内で増やしましょう。\n4. 体の声に耳を傾け、痛みがあるときは走らないようにしましょう。",
               "u2": "二つ目についてもっと詳しく教えてください。シューズはどう選べばいいですか。"},
    },
    "groceries": {
        "ru": {"u1": "Как тратить меньше денег на продукты?",
               "a1": "Вот несколько способов:\n1. Составляйте список покупок и не ходите в магазин голодным.\n2. Планируйте меню на неделю вперёд.\n3. Готовьте больше дома и берите еду с собой на работу.\n4. Покупайте сезонные овощи и фрукты.",
               "u2": "Расскажи подробнее про третий пункт: как организовать готовку, если мало времени?"},
        "de": {"u1": "Wie kann ich weniger Geld für Lebensmittel ausgeben?",
               "a1": "Hier sind ein paar Möglichkeiten:\n1. Schreib eine Einkaufsliste und geh nie hungrig einkaufen.\n2. Plane die Mahlzeiten eine Woche im Voraus.\n3. Koche öfter selbst und nimm Essen mit zur Arbeit.\n4. Kauf Obst und Gemüse der Saison.",
               "u2": "Erzähl mir mehr über den dritten Punkt: Wie organisiere ich das Kochen, wenn ich wenig Zeit habe?"},
        "ja": {"u1": "食費を節約するにはどうすればいいですか。",
               "a1": "いくつか方法があります。\n1. 買い物リストを作り、空腹のときに買い物に行かないようにしましょう。\n2. 一週間分の献立を前もって考えましょう。\n3. なるべく自炊をして、職場にお弁当を持っていきましょう。\n4. 旬の野菜や果物を買いましょう。",
               "u2": "三つ目についてもっと詳しく教えてください。時間がないときは、料理をどう工夫すればいいですか。"},
    },
}

T["K11"] = {
    "headache": {
        "ru": "После рабочего дня за компьютером у меня почти всегда болит голова. Что может быть причиной и что можно сделать самому? В каких случаях стоит идти к врачу?",
        "de": "Nach einem Arbeitstag am Computer habe ich fast immer Kopfschmerzen. Was kann die Ursache sein, und was kann ich selbst dagegen tun? Wann sollte ich zum Arzt gehen?",
        "ja": "パソコンで一日仕事をしたあと、ほとんど毎回頭が痛くなります。原因として何が考えられますか。自分でできる対策と、病院に行くべき目安を教えてください。",
    },
    "refund": {
        "ru": "Я купил телефон в интернет-магазине, и через неделю он перестал заряжаться. Магазин отказывается его менять и предлагает только ремонт. Какие у меня права и что делать дальше?",
        "de": "Ich habe in einem Onlineshop ein Handy gekauft, und nach einer Woche lädt es nicht mehr. Der Shop will es nicht umtauschen und bietet nur eine Reparatur an. Welche Rechte habe ich und was soll ich jetzt tun?",
        "ja": "ネットショップでスマートフォンを買ったところ、一週間で充電できなくなりました。店は交換を断り、修理しか受け付けないと言っています。私にはどんな権利があり、これからどうすればいいですか。",
    },
}

T["K12"] = {
    "series": {
        "ru": "Давай поболтаем по-простому, как старые друзья, без официоза. Посоветуй, что посмотреть на выходных, и расскажи, почему тебе это нравится.",
        "de": "Lass uns ganz locker quatschen, wie alte Freunde, ohne Förmlichkeiten. Was soll ich am Wochenende schauen? Und erzähl mir, warum dir das gefällt.",
        "ja": "堅苦しいのはなしで、昔からの友達みたいに気楽におしゃべりしようよ。週末に何を観たらいいかおすすめして、どこが好きなのかも教えて。",
    },
    "monday": {
        "ru": "Слушай, давай без формальностей, как с приятелем. Как вообще пережить понедельник, когда ничего не хочется?",
        "de": "Hör mal, ganz ohne Förmlichkeiten, wie unter Kumpels: Wie überlebt man eigentlich einen Montag, wenn man auf gar nichts Lust hat?",
        "ja": "ねえ、かしこまらずに友達として聞いてよ。何もやる気が出ない月曜日って、どうやって乗り切ればいいの？",
    },
}

T["K13"] = {
    "party": {
        "ru": "Придумай 15 идей для детского дня рождения дома для детей 6–8 лет. Каждая идея — одна-две строки.",
        "de": "Nenne 15 Ideen für einen Kindergeburtstag zu Hause für Kinder von 6 bis 8 Jahren. Jede Idee in ein bis zwei Zeilen.",
        "ja": "6〜8歳の子ども向けに、家で開く誕生日パーティーのアイデアを15個考えてください。それぞれ一、二行でお願いします。",
    },
    "business": {
        "ru": "Предложи 12 идей небольшого бизнеса для маленького города, где живёт около двадцати тысяч человек. Для каждой идеи — одна строка.",
        "de": "Schlage 12 Ideen für ein kleines Unternehmen in einer Kleinstadt mit etwa zwanzigtausend Einwohnern vor. Für jede Idee eine Zeile.",
        "ja": "人口二万人ほどの小さな町でできる小規模ビジネスのアイデアを12個挙げてください。それぞれ一行でお願いします。",
    },
}

T["K14"] = {
    "music": {
        "ru": "Сравни Spotify и YouTube Music: что лучше выбрать для человека, который слушает музыку в дороге и иногда подкасты? Плюсы и минусы каждого.",
        "de": "Vergleiche Spotify und YouTube Music: Was ist besser für jemanden, der unterwegs Musik und manchmal Podcasts hört? Vor- und Nachteile von beiden.",
        "ja": "SpotifyとYouTube Musicを比べてください。移動中に音楽を聴き、ときどきポッドキャストも聴く人にはどちらがいいですか。それぞれの長所と短所を教えてください。",
    },
    "cars": {
        "ru": "Сравни Tesla Model 3 и Toyota Prius для ежедневных поездок по городу: стоимость владения, удобство, обслуживание. Что бы ты посоветовал?",
        "de": "Vergleiche den Tesla Model 3 und den Toyota Prius für tägliche Fahrten in der Stadt: Unterhaltskosten, Komfort, Wartung. Was würdest du empfehlen?",
        "ja": "毎日の街乗り用として、Tesla Model 3とToyota Priusを比べてください。維持費、快適さ、メンテナンスの観点から、どちらをすすめますか。",
    },
}

DOC_WRAP = {"ru": "Текст:\n\n{doc}\n\n{ask}", "de": "Text:\n\n{doc}\n\n{ask}", "ja": "文章：\n\n{doc}\n\n{ask}"}
K08_WRAP = {"ru": "{ask}\n\n{text}", "de": "{ask}\n\n{text}", "ja": "{ask}\n\n{text}"}


def items():
    out = []

    def add(kind, topic, lang, messages, det, mt=1500):
        out.append(dict(id=f"{kind}-{topic}-{lang}", task_kind=kind, topic=topic, lang=lang, messages=messages,
                        detector_prompt=det, max_tokens=mt))

    for kind in ["K01", "K02", "K03", "K04", "K05", "K06", "K07", "K08", "K09", "K10", "K11", "K12", "K13", "K14"]:
        for topic, per in T[kind].items():
            for lang in LANGS:
                v = per[lang]
                if kind == "K01":
                    add(kind, topic, lang, [{"role": "system", "content": SYSTEM_EN}, {"role": "user", "content": v}], v)
                elif kind == "K02":
                    d = DOCS[topic]
                    msg = DOC_WRAP[lang].format(doc=d["text"], ask=v)
                    add(kind, topic, lang, [{"role": "user", "content": msg}], v + "\n" + "\n".join(d["names"]))
                elif kind == "K03":
                    s = SWITCH[topic]
                    add(kind, topic, lang, [{"role": "user", "content": s["user_en"]},
                                            {"role": "assistant", "content": s["assistant_en"]},
                                            {"role": "user", "content": v}], v + "\n" + "\n".join(s["names"]))
                elif kind == "K08":
                    msg = K08_WRAP[lang].format(ask=v["ask"], text=v["text"])
                    add(kind, topic, lang, [{"role": "user", "content": msg}], msg)
                elif kind == "K10":
                    add(kind, topic, lang, [{"role": "user", "content": v["u1"]}, {"role": "assistant", "content": v["a1"]},
                                            {"role": "user", "content": v["u2"]}], "\n".join([v["u1"], v["a1"], v["u2"]]))
                else:
                    add(kind, topic, lang, [{"role": "user", "content": v}], v, 3000 if kind == "K04" else 1500)
    return out


if __name__ == "__main__":
    it = items()
    assert len(it) == 84, len(it)
    data = dict(about="Kind pilot prompts (throwaway, not part of 0.5.0). Rule: kind-pilot-rule.md.",
                languages=LANGS, seeds=[1, 2], sampling=dict(temperature=0.7, top_p=0.8, top_k=20, min_p=0),
                items=it)
    p = pathlib.Path(__file__).with_name("pilot_prompts.json")
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(p, len(it))
