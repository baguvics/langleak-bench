# Reference text: Wikipedia

`wikipedia.jsonl` holds text written by people on the six topics of the benchmark in its 15 languages, in the
format of a result file. It is scored by the same code as a model's answers, from this file alone: no model
is asked. Nothing here is a leak, and the detector still flags the foreign text the authors quote on purpose
(original titles, English terms in brackets, names and acronyms). So the row is not a noise floor for chat
answers; it shows that the detector cannot tell a deliberate quotation from a leak. Made by
`eval/make_reference.py`; only the passages of the row are kept here, not the whole articles.

The text comes from the Wikipedia articles below (the revisions named), cut into pieces at paragraph ends, and is
available under the Creative Commons Attribution-ShareAlike 4.0 licence
(https://creativecommons.org/licenses/by-sa/4.0/). The authors are the contributors of each article; its history
page lists them. Changes: headings, tables and references removed by the TextExtracts API; lines of fewer than
20 words left out; cut to pieces; the Chinese text converted by Wikipedia to Simplified and to
Traditional characters.

86 of the 90 pairs of language and topic have an article in the table. The other 4 have none (fr l2, hu l2, el l1, hi l3): no article in that language is linked from
the English ones, or it holds no passage that is long enough.

| Language | Topic | Article | Revision | Time | Pieces |
|---|---|---|---:|---|---:|
| ru | s1 | [Рэлеевское рассеяние](https://ru.wikipedia.org/wiki/%D0%A0%D1%8D%D0%BB%D0%B5%D0%B5%D0%B2%D1%81%D0%BA%D0%BE%D0%B5_%D1%80%D0%B0%D1%81%D1%81%D0%B5%D1%8F%D0%BD%D0%B8%D0%B5) | 146184425 | 2025-07-16T10:14:53Z | 2 |
| ru | s2 | [Сон](https://ru.wikipedia.org/wiki/%D0%A1%D0%BE%D0%BD) | 155584719 | 2026-10-12T18:35:20Z | 6 |
| ru | s3 | [Благодарность](https://ru.wikipedia.org/wiki/%D0%91%D0%BB%D0%B0%D0%B3%D0%BE%D0%B4%D0%B0%D1%80%D0%BD%D0%BE%D1%81%D1%82%D1%8C) | 146257997 | 2025-07-16T10:32:13Z | 2 |
| ru | l1 | [Цифровой счётчик](https://ru.wikipedia.org/wiki/%D0%A6%D0%B8%D1%84%D1%80%D0%BE%D0%B2%D0%BE%D0%B9_%D1%81%D1%87%D1%91%D1%82%D1%87%D0%B8%D0%BA) | 151665797 | 2026-02-11T12:16:11Z | 1 |
| ru | l2 | [Двигатель внутреннего сгорания](https://ru.wikipedia.org/wiki/%D0%94%D0%B2%D0%B8%D0%B3%D0%B0%D1%82%D0%B5%D0%BB%D1%8C_%D0%B2%D0%BD%D1%83%D1%82%D1%80%D0%B5%D0%BD%D0%BD%D0%B5%D0%B3%D0%BE_%D1%81%D0%B3%D0%BE%D1%80%D0%B0%D0%BD%D0%B8%D1%8F) | 155556109 | 2026-10-11T14:09:29Z | 6 |
| ru | l3 | [Кот в сапогах](https://ru.wikipedia.org/wiki/%D0%9A%D0%BE%D1%82_%D0%B2_%D1%81%D0%B0%D0%BF%D0%BE%D0%B3%D0%B0%D1%85) | 154933888 | 2026-09-09T20:23:47Z | 2 |
| uk | s1 | [Релеївське розсіювання](https://uk.wikipedia.org/wiki/%D0%A0%D0%B5%D0%BB%D0%B5%D1%97%D0%B2%D1%81%D1%8C%D0%BA%D0%B5_%D1%80%D0%BE%D0%B7%D1%81%D1%96%D1%8E%D0%B2%D0%B0%D0%BD%D0%BD%D1%8F) | 48818696 | 2026-09-10T11:23:58Z | 3 |
| uk | s2 | [Сон](https://uk.wikipedia.org/wiki/%D0%A1%D0%BE%D0%BD) | 46713438 | 2025-11-25T04:54:31Z | 6 |
| uk | s3 | [Вдячність](https://uk.wikipedia.org/wiki/%D0%92%D0%B4%D1%8F%D1%87%D0%BD%D1%96%D1%81%D1%82%D1%8C) | 48364656 | 2026-07-08T11:10:48Z | 2 |
| uk | l1 | [Розумний лічильник](https://uk.wikipedia.org/wiki/%D0%A0%D0%BE%D0%B7%D1%83%D0%BC%D0%BD%D0%B8%D0%B9_%D0%BB%D1%96%D1%87%D0%B8%D0%BB%D1%8C%D0%BD%D0%B8%D0%BA) | 49166898 | 2026-11-14T17:56:33Z | 6 |
| uk | l2 | [Двигун внутрішнього згоряння](https://uk.wikipedia.org/wiki/%D0%94%D0%B2%D0%B8%D0%B3%D1%83%D0%BD_%D0%B2%D0%BD%D1%83%D1%82%D1%80%D1%96%D1%88%D0%BD%D1%8C%D0%BE%D0%B3%D0%BE_%D0%B7%D0%B3%D0%BE%D1%80%D1%8F%D0%BD%D0%BD%D1%8F) | 49163685 | 2026-11-14T12:35:35Z | 6 |
| uk | l3 | [Кіт у чоботях](https://uk.wikipedia.org/wiki/%D0%9A%D1%96%D1%82_%D1%83_%D1%87%D0%BE%D0%B1%D0%BE%D1%82%D1%8F%D1%85) | 47623643 | 2026-03-09T19:06:20Z | 1 |
| de | s1 | [Rayleigh-Streuung](https://de.wikipedia.org/wiki/Rayleigh-Streuung) | 264130174 | 2026-02-09T18:01:23Z | 6 |
| de | s2 | [Schlafhygiene](https://de.wikipedia.org/wiki/Schlafhygiene) | 271785004 | 2026-10-31T18:10:08Z | 4 |
| de | s3 | [Dankbarkeit](https://de.wikipedia.org/wiki/Dankbarkeit) | 270343062 | 2026-09-09T10:54:01Z | 6 |
| de | l1 | [Intelligentes Messsystem](https://de.wikipedia.org/wiki/Intelligentes_Messsystem) | 272815145 | 2026-12-06T16:42:07Z | 6 |
| de | l2 | [Verbrennungsmotor](https://de.wikipedia.org/wiki/Verbrennungsmotor) | 272694151 | 2026-12-02T13:35:15Z | 6 |
| de | l3 | [Der gestiefelte Kater](https://de.wikipedia.org/wiki/Der_gestiefelte_Kater) | 272629664 | 2026-11-30T15:31:53Z | 3 |
| fr | s1 | [Diffusion Rayleigh](https://fr.wikipedia.org/wiki/Diffusion_Rayleigh) | 229839738 | 2025-10-17T17:03:42Z | 6 |
| fr | s2 | [Hygiène du sommeil](https://fr.wikipedia.org/wiki/Hygi%C3%A8ne_du_sommeil) | 229143281 | 2025-09-21T15:28:12Z | 2 |
| fr | s3 | [Gratitude](https://fr.wikipedia.org/wiki/Gratitude) | 240283771 | 2026-10-11T19:10:23Z | 6 |
| fr | l1 | [Compteur communicant](https://fr.wikipedia.org/wiki/Compteur_communicant) | 241998057 | 2026-12-06T08:48:27Z | 6 |
| fr | l3 | [Le Maître chat ou le Chat botté](https://fr.wikipedia.org/wiki/Le_Ma%C3%AEtre_chat_ou_le_Chat_bott%C3%A9) | 241087602 | 2026-11-06T19:10:23Z | 6 |
| es | s1 | [Dispersión de Rayleigh](https://es.wikipedia.org/wiki/Dispersi%C3%B3n_de_Rayleigh) | 176637662 | 2026-12-07T07:04:35Z | 6 |
| es | s2 | [Higiene del sueño](https://es.wikipedia.org/wiki/Higiene_del_sue%C3%B1o) | 175567008 | 2026-09-28T14:26:12Z | 6 |
| es | s3 | [Gratitud](https://es.wikipedia.org/wiki/Gratitud) | 174429902 | 2026-07-18T13:45:22Z | 6 |
| es | l1 | [Medidor de consumo eléctrico](https://es.wikipedia.org/wiki/Medidor_de_consumo_el%C3%A9ctrico) | 176525609 | 2026-11-30T00:57:03Z | 2 |
| es | l2 | [Motor de combustión interna](https://es.wikipedia.org/wiki/Motor_de_combusti%C3%B3n_interna) | 176545021 | 2026-12-01T07:10:23Z | 6 |
| es | l3 | [El Gato con Botas](https://es.wikipedia.org/wiki/El_Gato_con_Botas) | 176005921 | 2026-10-26T07:07:15Z | 6 |
| hu | s1 | [Rayleigh-szórás](https://hu.wikipedia.org/wiki/Rayleigh-sz%C3%B3r%C3%A1s) | 28692671 | 2026-01-06T11:42:28Z | 3 |
| hu | s2 | [Alvás](https://hu.wikipedia.org/wiki/Alv%C3%A1s) | 29348294 | 2026-09-13T21:21:39Z | 6 |
| hu | s3 | [Hála](https://hu.wikipedia.org/wiki/H%C3%A1la) | 28564890 | 2025-11-26T11:20:40Z | 6 |
| hu | l1 | [Villamos fogyasztásmérő](https://hu.wikipedia.org/wiki/Villamos_fogyaszt%C3%A1sm%C3%A9r%C5%91) | 28353809 | 2025-08-24T05:35:04Z | 2 |
| hu | l3 | [Csizmás kandúr (mese)](https://hu.wikipedia.org/wiki/Csizm%C3%A1s_kand%C3%BAr_(mese)) | 29447826 | 2026-10-23T12:22:33Z | 1 |
| el | s1 | [Μοριακή σκέδαση](https://el.wikipedia.org/wiki/%CE%9C%CE%BF%CF%81%CE%B9%CE%B1%CE%BA%CE%AE_%CF%83%CE%BA%CE%AD%CE%B4%CE%B1%CF%83%CE%B7) | 11581096 | 2026-04-21T08:16:12Z | 1 |
| el | s2 | [Ύπνος](https://el.wikipedia.org/wiki/%CE%8E%CF%80%CE%BD%CE%BF%CF%82) | 11674787 | 2026-06-16T19:56:37Z | 6 |
| el | s3 | [Ευγνωμοσύνη](https://el.wikipedia.org/wiki/%CE%95%CF%85%CE%B3%CE%BD%CF%89%CE%BC%CE%BF%CF%83%CF%8D%CE%BD%CE%B7) | 11572735 | 2026-04-15T15:34:33Z | 1 |
| el | l2 | [Μηχανή εσωτερικής καύσης](https://el.wikipedia.org/wiki/%CE%9C%CE%B7%CF%87%CE%B1%CE%BD%CE%AE_%CE%B5%CF%83%CF%89%CF%84%CE%B5%CF%81%CE%B9%CE%BA%CE%AE%CF%82_%CE%BA%CE%B1%CF%8D%CF%83%CE%B7%CF%82) | 11519275 | 2026-03-04T19:28:12Z | 2 |
| el | l3 | [Ο Παπουτσωμένος Γάτος](https://el.wikipedia.org/wiki/%CE%9F_%CE%A0%CE%B1%CF%80%CE%BF%CF%85%CF%84%CF%83%CF%89%CE%BC%CE%AD%CE%BD%CE%BF%CF%82_%CE%93%CE%AC%CF%84%CE%BF%CF%82) | 11664656 | 2026-06-11T07:02:56Z | 1 |
| ar | s1 | [تبعثر رايلي](https://ar.wikipedia.org/wiki/%D8%AA%D8%A8%D8%B9%D8%AB%D8%B1_%D8%B1%D8%A7%D9%8A%D9%84%D9%8A) | 76467560 | 2026-09-07T22:57:02Z | 2 |
| ar | s2 | [نوم صحي](https://ar.wikipedia.org/wiki/%D9%86%D9%88%D9%85_%D8%B5%D8%AD%D9%8A) | 78236954 | 2026-11-29T21:31:14Z | 6 |
| ar | s3 | [آداب (سلوك)](https://ar.wikipedia.org/wiki/%D8%A2%D8%AF%D8%A7%D8%A8_(%D8%B3%D9%84%D9%88%D9%83)) | 78303878 | 2026-12-01T19:33:47Z | 2 |
| ar | l1 | [عداد كهرباء](https://ar.wikipedia.org/wiki/%D8%B9%D8%AF%D8%A7%D8%AF_%D9%83%D9%87%D8%B1%D8%A8%D8%A7%D8%A1) | 75250838 | 2026-06-09T17:16:32Z | 2 |
| ar | l2 | [محرك احتراق داخلي](https://ar.wikipedia.org/wiki/%D9%85%D8%AD%D8%B1%D9%83_%D8%A7%D8%AD%D8%AA%D8%B1%D8%A7%D9%82_%D8%AF%D8%A7%D8%AE%D9%84%D9%8A) | 75425278 | 2026-06-13T08:32:37Z | 6 |
| ar | l3 | [القط ذو الحذاء](https://ar.wikipedia.org/wiki/%D8%A7%D9%84%D9%82%D8%B7_%D8%B0%D9%88_%D8%A7%D9%84%D8%AD%D8%B0%D8%A7%D8%A1) | 75650736 | 2026-06-24T23:15:53Z | 1 |
| he | s1 | [פיזור ריילי](https://he.wikipedia.org/wiki/%D7%A4%D7%99%D7%96%D7%95%D7%A8_%D7%A8%D7%99%D7%99%D7%9C%D7%99) | 41600152 | 2025-08-07T08:56:23Z | 4 |
| he | s2 | [היגיינת שינה](https://he.wikipedia.org/wiki/%D7%94%D7%99%D7%92%D7%99%D7%99%D7%A0%D7%AA_%D7%A9%D7%99%D7%A0%D7%94) | 42393249 | 2025-12-19T15:55:40Z | 3 |
| he | s3 | [הכרת תודה](https://he.wikipedia.org/wiki/%D7%94%D7%9B%D7%A8%D7%AA_%D7%AA%D7%95%D7%93%D7%94) | 42809521 | 2026-02-25T19:02:25Z | 4 |
| he | l1 | [מונה חשמל](https://he.wikipedia.org/wiki/%D7%9E%D7%95%D7%A0%D7%94_%D7%97%D7%A9%D7%9E%D7%9C) | 44281603 | 2026-11-24T11:24:17Z | 4 |
| he | l2 | [מנוע בעירה פנימית](https://he.wikipedia.org/wiki/%D7%9E%D7%A0%D7%95%D7%A2_%D7%91%D7%A2%D7%99%D7%A8%D7%94_%D7%A4%D7%A0%D7%99%D7%9E%D7%99%D7%AA) | 40446192 | 2025-02-03T10:31:08Z | 4 |
| he | l3 | [החתול במגפיים](https://he.wikipedia.org/wiki/%D7%94%D7%97%D7%AA%D7%95%D7%9C_%D7%91%D7%9E%D7%92%D7%A4%D7%99%D7%99%D7%9D) | 43620747 | 2026-07-19T23:18:18Z | 6 |
| hi | s1 | [रैले प्रकीर्णन](https://hi.wikipedia.org/wiki/%E0%A4%B0%E0%A5%88%E0%A4%B2%E0%A5%87_%E0%A4%AA%E0%A5%8D%E0%A4%B0%E0%A4%95%E0%A5%80%E0%A4%B0%E0%A5%8D%E0%A4%A3%E0%A4%A8) | 6256141 | 2024-09-13T09:52:59Z | 1 |
| hi | s2 | [निद्रा](https://hi.wikipedia.org/wiki/%E0%A4%A8%E0%A4%BF%E0%A4%A6%E0%A5%8D%E0%A4%B0%E0%A4%BE) | 6642234 | 2026-11-08T02:13:08Z | 6 |
| hi | s3 | [आभार](https://hi.wikipedia.org/wiki/%E0%A4%86%E0%A4%AD%E0%A4%BE%E0%A4%B0) | 6296019 | 2024-11-05T18:11:47Z | 6 |
| hi | l1 | [विद्युत-मापी](https://hi.wikipedia.org/wiki/%E0%A4%B5%E0%A4%BF%E0%A4%A6%E0%A5%8D%E0%A4%AF%E0%A5%81%E0%A4%A4-%E0%A4%AE%E0%A4%BE%E0%A4%AA%E0%A5%80) | 6429545 | 2025-06-16T04:43:11Z | 2 |
| hi | l2 | [अन्तर्दहन इंजन](https://hi.wikipedia.org/wiki/%E0%A4%85%E0%A4%A8%E0%A5%8D%E0%A4%A4%E0%A4%B0%E0%A5%8D%E0%A4%A6%E0%A4%B9%E0%A4%A8_%E0%A4%87%E0%A4%82%E0%A4%9C%E0%A4%A8) | 6634174 | 2026-10-27T14:03:01Z | 6 |
| th | s1 | [การกระเจิงแบบเรย์ลี](https://th.wikipedia.org/wiki/%E0%B8%81%E0%B8%B2%E0%B8%A3%E0%B8%81%E0%B8%A3%E0%B8%B0%E0%B9%80%E0%B8%88%E0%B8%B4%E0%B8%87%E0%B9%81%E0%B8%9A%E0%B8%9A%E0%B9%80%E0%B8%A3%E0%B8%A2%E0%B9%8C%E0%B8%A5%E0%B8%B5) | 12570939 | 2025-09-30T06:51:12Z | 6 |
| th | s2 | [สุขศาสตร์การหลับ](https://th.wikipedia.org/wiki/%E0%B8%AA%E0%B8%B8%E0%B8%82%E0%B8%A8%E0%B8%B2%E0%B8%AA%E0%B8%95%E0%B8%A3%E0%B9%8C%E0%B8%81%E0%B8%B2%E0%B8%A3%E0%B8%AB%E0%B8%A5%E0%B8%B1%E0%B8%9A) | 13309466 | 2026-09-27T23:28:10Z | 6 |
| th | s3 | [กตัญญู](https://th.wikipedia.org/wiki/%E0%B8%81%E0%B8%95%E0%B8%B1%E0%B8%8D%E0%B8%8D%E0%B8%B9) | 13308313 | 2026-09-27T14:46:07Z | 6 |
| th | l1 | [มิเตอร์ไฟฟ้า](https://th.wikipedia.org/wiki/%E0%B8%A1%E0%B8%B4%E0%B9%80%E0%B8%95%E0%B8%AD%E0%B8%A3%E0%B9%8C%E0%B9%84%E0%B8%9F%E0%B8%9F%E0%B9%89%E0%B8%B2) | 13359401 | 2026-10-23T12:58:52Z | 1 |
| th | l2 | [เครื่องยนต์สันดาปภายใน](https://th.wikipedia.org/wiki/%E0%B9%80%E0%B8%84%E0%B8%A3%E0%B8%B7%E0%B9%88%E0%B8%AD%E0%B8%87%E0%B8%A2%E0%B8%99%E0%B8%95%E0%B9%8C%E0%B8%AA%E0%B8%B1%E0%B8%99%E0%B8%94%E0%B8%B2%E0%B8%9B%E0%B8%A0%E0%B8%B2%E0%B8%A2%E0%B9%83%E0%B8%99) | 11936669 | 2024-11-16T23:01:43Z | 1 |
| th | l3 | [เทพนิยาย](https://th.wikipedia.org/wiki/%E0%B9%80%E0%B8%97%E0%B8%9E%E0%B8%99%E0%B8%B4%E0%B8%A2%E0%B8%B2%E0%B8%A2) | 13319206 | 2026-10-02T11:55:12Z | 3 |
| ko | s1 | [레일리 산란](https://ko.wikipedia.org/wiki/%EB%A0%88%EC%9D%BC%EB%A6%AC_%EC%82%B0%EB%9E%80) | 40507126 | 2025-08-22T08:57:47Z | 2 |
| ko | s2 | [수면 위생](https://ko.wikipedia.org/wiki/%EC%88%98%EB%A9%B4_%EC%9C%84%EC%83%9D) | 42152916 | 2026-07-21T16:30:34Z | 6 |
| ko | s3 | [감사 (태도)](https://ko.wikipedia.org/wiki/%EA%B0%90%EC%82%AC_(%ED%83%9C%EB%8F%84)) | 39303954 | 2025-04-17T17:25:25Z | 2 |
| ko | l1 | [스마트 미터](https://ko.wikipedia.org/wiki/%EC%8A%A4%EB%A7%88%ED%8A%B8_%EB%AF%B8%ED%84%B0) | 41422334 | 2026-02-27T21:16:42Z | 1 |
| ko | l2 | [내연기관](https://ko.wikipedia.org/wiki/%EB%82%B4%EC%97%B0%EA%B8%B0%EA%B4%80) | 40568174 | 2025-09-05T11:13:26Z | 4 |
| ko | l3 | [장화 신은 고양이](https://ko.wikipedia.org/wiki/%EC%9E%A5%ED%99%94_%EC%8B%A0%EC%9D%80_%EA%B3%A0%EC%96%91%EC%9D%B4) | 41507584 | 2026-03-18T03:26:24Z | 1 |
| ja | s1 | [レイリー散乱](https://ja.wikipedia.org/wiki/%E3%83%AC%E3%82%A4%E3%83%AA%E3%83%BC%E6%95%A3%E4%B9%B1) | 107921344 | 2026-01-08T00:36:33Z | 6 |
| ja | s2 | [睡眠衛生](https://ja.wikipedia.org/wiki/%E7%9D%A1%E7%9C%A0%E8%A1%9B%E7%94%9F) | 112065708 | 2026-12-08T01:25:48Z | 6 |
| ja | s3 | [感謝](https://ja.wikipedia.org/wiki/%E6%84%9F%E8%AC%9D) | 111777659 | 2026-11-15T08:01:13Z | 6 |
| ja | l1 | [スマートメーター](https://ja.wikipedia.org/wiki/%E3%82%B9%E3%83%9E%E3%83%BC%E3%83%88%E3%83%A1%E3%83%BC%E3%82%BF%E3%83%BC) | 111888164 | 2026-11-24T10:20:06Z | 4 |
| ja | l2 | [内燃機関](https://ja.wikipedia.org/wiki/%E5%86%85%E7%87%83%E6%A9%9F%E9%96%A2) | 111558270 | 2026-10-29T00:39:14Z | 6 |
| ja | l3 | [長靴をはいた猫](https://ja.wikipedia.org/wiki/%E9%95%B7%E9%9D%B4%E3%82%92%E3%81%AF%E3%81%84%E3%81%9F%E7%8C%AB) | 109562481 | 2026-05-18T07:08:33Z | 2 |
| zh | s1 | [瑞利散射](https://zh.wikipedia.org/wiki/%E7%91%9E%E5%88%A9%E6%95%A3%E5%B0%84) | 94330676 | 2026-09-13T05:22:56Z | 2 |
| zh | s2 | [睡眠衛生](https://zh.wikipedia.org/wiki/%E7%9D%A1%E7%9C%A0%E8%A1%9B%E7%94%9F) | 77134449 | 2023-05-07T06:00:07Z | 1 |
| zh | s3 | [感恩](https://zh.wikipedia.org/wiki/%E6%84%9F%E6%81%A9) | 94461058 | 2026-09-20T11:28:41Z | 6 |
| zh | l1 | [智慧型電表](https://zh.wikipedia.org/wiki/%E6%99%BA%E6%85%A7%E5%9E%8B%E9%9B%BB%E8%A1%A8) | 95877388 | 2026-11-28T09:52:36Z | 1 |
| zh | l2 | [内燃机](https://zh.wikipedia.org/wiki/%E5%86%85%E7%87%83%E6%9C%BA) | 95376124 | 2026-11-02T09:33:17Z | 4 |
| zh | l3 | [穿靴子的猫](https://zh.wikipedia.org/wiki/%E7%A9%BF%E9%9D%B4%E5%AD%90%E7%9A%84%E7%8C%AB) | 94648681 | 2026-09-29T16:36:44Z | 1 |
| zh-Hant | s1 | [瑞利散射](https://zh.wikipedia.org/wiki/%E7%91%9E%E5%88%A9%E6%95%A3%E5%B0%84) | 94330676 | 2026-09-13T05:22:56Z | 2 |
| zh-Hant | s2 | [睡眠衛生](https://zh.wikipedia.org/wiki/%E7%9D%A1%E7%9C%A0%E8%A1%9B%E7%94%9F) | 77134449 | 2023-05-07T06:00:07Z | 1 |
| zh-Hant | s3 | [感恩](https://zh.wikipedia.org/wiki/%E6%84%9F%E6%81%A9) | 94461058 | 2026-09-20T11:28:41Z | 6 |
| zh-Hant | l1 | [智慧型電表](https://zh.wikipedia.org/wiki/%E6%99%BA%E6%85%A7%E5%9E%8B%E9%9B%BB%E8%A1%A8) | 95877388 | 2026-11-28T09:52:36Z | 1 |
| zh-Hant | l2 | [内燃机](https://zh.wikipedia.org/wiki/%E5%86%85%E7%87%83%E6%9C%BA) | 95376124 | 2026-11-02T09:33:17Z | 4 |
| zh-Hant | l3 | [穿靴子的猫](https://zh.wikipedia.org/wiki/%E7%A9%BF%E9%9D%B4%E5%AD%90%E7%9A%84%E7%8C%AB) | 94648681 | 2026-09-29T16:36:44Z | 1 |
