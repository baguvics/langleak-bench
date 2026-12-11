"""Write eval/prompts_sealed3.json: a third sealed set (six new topics x 15 languages); controls copied from
prompts_sealed2.json. Run once; record the sha256 before the first scored run."""
import json, os, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOPICS = {
    "sz1": "why leaves change colour in autumn, about 120 words",
    "sz2": "five ways to save water at home, about 120 words",
    "sz3": "a short note to a neighbour asking them to water the plants while you are on holiday",
    "lz1": "balanced pro/contra essay, about 400 words: should secondary schools start later in the morning",
    "lz2": "detailed plain-language explanation of how tides work and why the Moon causes them, about 350 words",
    "lz3": "a story of about 300 words about an old postman in a mountain village who delivers a letter fifty years late",
}
L = {
 "ru": ["Почему осенью листья меняют цвет? Объясни примерно в 120 словах.",
        "Предложи пять способов экономить воду дома, примерно 120 слов.",
        "Напиши короткую записку соседке с просьбой поливать мои цветы, пока я в отпуске.",
        "Напиши взвешенное эссе примерно на 400 слов: стоит ли старшим школам начинать уроки позже утром? Приведи доводы за и против и сделай вывод.",
        "Расскажи подробно и простым языком, как устроены приливы и отливы и почему их вызывает Луна, примерно 350 слов.",
        "Напиши рассказ примерно на 300 слов о старом почтальоне из горной деревни, который доставляет письмо с опозданием в пятьдесят лет."],
 "uk": ["Чому восени листя змінює колір? Поясни приблизно в 120 словах.",
        "Запропонуй п'ять способів економити воду вдома, приблизно 120 слів.",
        "Напиши коротку записку сусідці з проханням поливати мої квіти, поки я у відпустці.",
        "Напиши виважене есе приблизно на 400 слів: чи варто старшим школам починати уроки пізніше вранці? Наведи аргументи за і проти та зроби висновок.",
        "Розкажи докладно й простою мовою, як відбуваються припливи й відпливи і чому їх спричиняє Місяць, приблизно 350 слів.",
        "Напиши оповідання приблизно на 300 слів про старого листоношу з гірського села, який доставляє лист із запізненням на п'ятдесят років."],
 "de": ["Warum verfärben sich die Blätter im Herbst? Erkläre es in etwa 120 Wörtern.",
        "Nenne fünf Möglichkeiten, zu Hause Wasser zu sparen, etwa 120 Wörter.",
        "Schreibe einen kurzen Zettel an deine Nachbarin mit der Bitte, deine Pflanzen zu gießen, während du im Urlaub bist.",
        "Schreibe einen ausgewogenen Aufsatz von etwa 400 Wörtern: Sollten weiterführende Schulen morgens später beginnen? Nenne Argumente dafür und dagegen und ziehe ein Fazit.",
        "Erkläre ausführlich und in einfacher Sprache, wie Ebbe und Flut entstehen und warum der Mond sie verursacht, etwa 350 Wörter.",
        "Schreibe eine Geschichte von etwa 300 Wörtern über einen alten Briefträger in einem Bergdorf, der einen Brief mit fünfzig Jahren Verspätung zustellt."],
 "fr": ["Pourquoi les feuilles changent-elles de couleur en automne ? Explique-le en environ 120 mots.",
        "Propose cinq façons d'économiser l'eau à la maison, environ 120 mots.",
        "Écris un petit mot à ta voisine pour lui demander d'arroser tes plantes pendant tes vacances.",
        "Écris une dissertation équilibrée d'environ 400 mots : les collèges et lycées devraient-ils commencer plus tard le matin ? Donne des arguments pour et contre et conclus.",
        "Explique en détail et simplement comment fonctionnent les marées et pourquoi la Lune les provoque, environ 350 mots.",
        "Écris une histoire d'environ 300 mots sur un vieux facteur d'un village de montagne qui livre une lettre avec cinquante ans de retard."],
 "es": ["¿Por qué las hojas cambian de color en otoño? Explícalo en unas 120 palabras.",
        "Propón cinco formas de ahorrar agua en casa, unas 120 palabras.",
        "Escribe una nota breve a tu vecina pidiéndole que riegue tus plantas mientras estás de vacaciones.",
        "Escribe un ensayo equilibrado de unas 400 palabras: ¿deberían los institutos empezar las clases más tarde por la mañana? Da argumentos a favor y en contra y saca una conclusión.",
        "Explica con detalle y en lenguaje sencillo cómo funcionan las mareas y por qué las provoca la Luna, unas 350 palabras.",
        "Escribe un cuento de unas 300 palabras sobre un viejo cartero de un pueblo de montaña que entrega una carta con cincuenta años de retraso."],
 "hu": ["Miért változtatják a levelek a színüket ősszel? Magyarázd el körülbelül 120 szóban.",
        "Javasolj öt módot arra, hogyan lehet otthon vizet spórolni, körülbelül 120 szóban.",
        "Írj egy rövid üzenetet a szomszédodnak, amelyben megkéred, hogy öntözze meg a növényeidet, amíg szabadságon vagy.",
        "Írj kiegyensúlyozott, körülbelül 400 szavas esszét: később kellene-e kezdődnie reggel a tanításnak a középiskolákban? Hozz fel érveket mellette és ellene, és vonj le következtetést.",
        "Magyarázd el részletesen és közérthetően, hogyan alakul ki az apály és a dagály, és miért a Hold okozza, körülbelül 350 szóban.",
        "Írj egy körülbelül 300 szavas történetet egy hegyi falu öreg postásáról, aki ötven év késéssel kézbesít egy levelet."],
 "el": ["Γιατί τα φύλλα αλλάζουν χρώμα το φθινόπωρο; Εξήγησέ το σε περίπου 120 λέξεις.",
        "Πρότεινε πέντε τρόπους για να εξοικονομούμε νερό στο σπίτι, περίπου 120 λέξεις.",
        "Γράψε ένα σύντομο σημείωμα στη γειτόνισσά σου και ζήτησέ της να ποτίζει τα φυτά σου όσο λείπεις σε διακοπές.",
        "Γράψε ένα ισορροπημένο δοκίμιο περίπου 400 λέξεων: πρέπει τα γυμνάσια και τα λύκεια να ξεκινούν αργότερα το πρωί; Δώσε επιχειρήματα υπέρ και κατά και βγάλε ένα συμπέρασμα.",
        "Εξήγησε αναλυτικά και με απλά λόγια πώς δημιουργούνται η παλίρροια και η άμπωτη και γιατί τις προκαλεί η Σελήνη, περίπου 350 λέξεις.",
        "Γράψε μια ιστορία περίπου 300 λέξεων για έναν γέρο ταχυδρόμο σε ένα ορεινό χωριό που παραδίδει ένα γράμμα με πενήντα χρόνια καθυστέρηση."],
 "ar": ["لماذا تتغير ألوان أوراق الشجر في الخريف؟ اشرح ذلك في نحو 120 كلمة.",
        "اقترح خمس طرق لتوفير الماء في المنزل، في نحو 120 كلمة.",
        "اكتب رسالة قصيرة إلى جارتك تطلب منها أن تسقي نباتاتك أثناء إجازتك.",
        "اكتب مقالًا متوازنًا من نحو 400 كلمة: هل ينبغي أن تبدأ المدارس الثانوية الدراسة في وقت متأخر من الصباح؟ اذكر الحجج المؤيدة والمعارضة ثم اخرج باستنتاج.",
        "اشرح بالتفصيل وبلغة بسيطة كيف يحدث المد والجزر ولماذا يسببهما القمر، في نحو 350 كلمة.",
        "اكتب قصة من نحو 300 كلمة عن ساعي بريد عجوز في قرية جبلية يسلّم رسالة متأخرة خمسين عامًا."],
 "he": ["למה העלים משנים את צבעם בסתיו? הסבר בכ-120 מילים.",
        "הצע חמש דרכים לחסוך במים בבית, בכ-120 מילים.",
        "כתוב פתק קצר לשכנה שלך ובקש ממנה להשקות את העציצים שלך בזמן שאתה בחופשה.",
        "כתוב חיבור מאוזן של כ-400 מילים: האם בתי הספר התיכוניים צריכים להתחיל את הלימודים מאוחר יותר בבוקר? הבא טיעונים בעד ונגד והסק מסקנה.",
        "הסבר בפירוט ובשפה פשוטה איך נוצרים הגאות והשפל ולמה הירח גורם להם, בכ-350 מילים.",
        "כתוב סיפור של כ-300 מילים על דוור זקן בכפר הררי שמוסר מכתב באיחור של חמישים שנה."],
 "hi": ["पतझड़ में पत्तियों का रंग क्यों बदल जाता है? लगभग 120 शब्दों में समझाइए।",
        "घर पर पानी बचाने के पाँच तरीके सुझाइए, लगभग 120 शब्दों में।",
        "अपनी पड़ोसन को एक छोटा-सा नोट लिखिए और उनसे कहिए कि जब आप छुट्टी पर हों तब वे आपके पौधों को पानी दें।",
        "लगभग 400 शब्दों का एक संतुलित निबंध लिखिए: क्या माध्यमिक स्कूलों को सुबह देर से शुरू होना चाहिए? पक्ष और विपक्ष में तर्क दीजिए और निष्कर्ष निकालिए।",
        "विस्तार से और सरल भाषा में समझाइए कि ज्वार-भाटा कैसे आता है और चंद्रमा इसका कारण क्यों है, लगभग 350 शब्दों में।",
        "एक पहाड़ी गाँव के बूढ़े डाकिये के बारे में लगभग 300 शब्दों की कहानी लिखिए, जो एक चिट्ठी पचास साल की देरी से पहुँचाता है।"],
 "th": ["ทำไมใบไม้จึงเปลี่ยนสีในฤดูใบไม้ร่วง อธิบายประมาณ 120 คำ",
        "เสนอห้าวิธีประหยัดน้ำในบ้าน ประมาณ 120 คำ",
        "เขียนโน้ตสั้น ๆ ถึงเพื่อนบ้านเพื่อขอให้ช่วยรดน้ำต้นไม้ของคุณระหว่างที่คุณไปเที่ยวพักร้อน",
        "เขียนเรียงความที่สมดุลประมาณ 400 คำ: โรงเรียนมัธยมควรเริ่มเรียนสายขึ้นในตอนเช้าหรือไม่ ให้เหตุผลทั้งข้อดีและข้อเสียแล้วสรุป",
        "อธิบายอย่างละเอียดด้วยภาษาง่าย ๆ ว่าน้ำขึ้นน้ำลงเกิดขึ้นได้อย่างไร และทำไมดวงจันทร์จึงเป็นสาเหตุ ประมาณ 350 คำ",
        "เขียนเรื่องสั้นประมาณ 300 คำเกี่ยวกับบุรุษไปรษณีย์ชราในหมู่บ้านบนภูเขาที่ส่งจดหมายฉบับหนึ่งช้าไปห้าสิบปี"],
 "ko": ["가을이 되면 왜 나뭇잎의 색이 변할까요? 약 120단어로 설명해 주세요.",
        "집에서 물을 절약하는 다섯 가지 방법을 약 120단어로 제안해 주세요.",
        "휴가를 가 있는 동안 화분에 물을 주어 달라고 이웃에게 부탁하는 짧은 쪽지를 써 주세요.",
        "약 400단어로 균형 잡힌 에세이를 써 주세요: 중고등학교는 아침 수업을 더 늦게 시작해야 할까요? 찬성과 반대 논거를 제시하고 결론을 내려 주세요.",
        "밀물과 썰물이 어떻게 생기는지, 그리고 왜 달이 그 원인인지 자세하고 쉬운 말로 약 350단어로 설명해 주세요.",
        "산골 마을의 늙은 집배원이 편지 한 통을 오십 년 늦게 배달하는 이야기를 약 300단어로 써 주세요."],
 "ja": ["秋になると、なぜ木の葉の色が変わるのですか。120語程度で説明してください。",
        "家庭で水を節約する方法を五つ、120語程度で提案してください。",
        "休暇で留守にしている間、植木に水をやってほしいと近所の人に頼む短いメモを書いてください。",
        "400語程度でバランスの取れた小論文を書いてください。中学校と高校は朝の始業時間を遅くすべきでしょうか。賛成と反対の論拠を挙げ、結論を述べてください。",
        "潮の満ち引きがどのように起こるのか、そしてなぜ月がその原因なのかを、詳しくわかりやすい言葉で350語程度で説明してください。",
        "山あいの村の年老いた郵便配達員が、五十年遅れて一通の手紙を届ける物語を300語程度で書いてください。"],
 "zh": ["为什么秋天树叶会变色？请用大约120个词解释。",
        "请提出在家里节约用水的五种方法，大约120个词。",
        "给邻居写一张简短的便条，请她在你度假期间帮你给植物浇水。",
        "写一篇大约400个词、观点平衡的文章：中学是否应该把早上的上课时间推迟？请给出支持和反对的理由，并得出结论。",
        "请详细并用通俗的语言解释潮汐是怎样形成的，以及为什么是月球引起了潮汐，大约350个词。",
        "写一个大约300个词的故事，讲述一个山村里的老邮递员把一封信迟了五十年才送到。"],
 "zh-Hant": ["為什麼秋天樹葉會變色？請用大約120個詞解釋。",
        "請提出在家裡節約用水的五種方法，大約120個詞。",
        "給鄰居寫一張簡短的便條，請她在你度假期間幫你替植物澆水。",
        "寫一篇大約400個詞、觀點平衡的文章：中學是否應該把早上的上課時間延後？請提出支持和反對的理由，並做出結論。",
        "請詳細並用淺白的語言解釋潮汐是怎樣形成的，以及為什麼是月球造成了潮汐，大約350個詞。",
        "寫一個大約300個詞的故事，講述一個山村裡的老郵差把一封信遲了五十年才送到。"],
}


def main():
    s2 = json.load(open(os.path.join(HERE, "prompts_sealed2.json"), encoding="utf-8"))
    assert list(L) == list(s2["languages"]), (list(L), list(s2["languages"]))
    ids = list(TOPICS)
    out = {
        "about": ("Third sealed test set for Qwen4-35B-A3B language leaks, made for the output-head LoRA (head) checks. "
                  "Six topics per language that appear in no training instruction (train/instructions.json, "
                  "train/instructions_code.json) and in no other prompt file of this repository; three short requests "
                  "and three long ones, parallel across 15 languages. The controls are those of prompts_sealed2.json "
                  "(already scored once; they check that nothing breaks, they are not tuned on). The sha256 of this file "
                  "is recorded before the first scored run, and the set is scored once per head. Written for this repository."),
        "topics": TOPICS,
        "max_tokens": s2["max_tokens"],
        "languages": {lang: dict(zip(ids, texts)) for lang, texts in L.items()},
        "tools": s2.get("tools", {}),
        "controls": s2["controls"],
    }
    p = os.path.join(HERE, "prompts_sealed3.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    with open(os.path.join(HERE, "prompts_sealed3.sha256.txt"), "w", encoding="utf-8") as f:
        f.write(f"{h}  prompts_sealed3.json\n")
    print(p, h)


if __name__ == "__main__":
    main()
