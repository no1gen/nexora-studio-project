"""Word lists for the language switch of the website. English phrase -> (Russian, Uzbek).

    python src/i18n_words.py      # writes docs/i18n.ru.js and docs/i18n.uz.js

"#" stands for a number that the page fills in ("#1", "#2" when the order differs).
A phrase missing here simply stays in English on the site.
"""
import json
from pathlib import Path

W = {
    # ---- top bar and common words
    "Overview": ("Обзор", "Umumiy"),
    "Flood map": ("Карта затопления", "Toshqin xaritasi"),
    "#D view": ("#D-вид", "#D koʻrinish"),
    "Field sheet": ("Лист для выезда", "Dala varaqasi"),
    "Open the flood map": ("Открыть карту затопления", "Toshqin xaritasini ochish"),
    "About this project": ("О проекте", "Loyiha haqida"),
    "Mirob · Flood map": ("Mirob · Карта затопления", "Mirob · Toshqin xaritasi"),
    "Mirob · Field sheet": ("Mirob · Лист для выезда", "Mirob · Dala varaqasi"),
    "Mirob · #D view": ("Mirob · #D-вид", "Mirob · #D koʻrinish"),
    "Mirob · See where the water went": ("Mirob · Куда ушла вода", "Mirob · Suv qayerga ketganini koʻring"),
    "Sentinel# · # Apr → # May #": ("Sentinel# · # апр → # мая #", "Sentinel# · # apr → # may #"),
    "Sentinel# · # Aug → # Aug #": ("Sentinel# · # авг → # авг #", "Sentinel# · # avg → # avg #"),
    "Sardoba, Uzbekistan · #": ("Сардоба, Узбекистан · #", "Sardoba, Oʻzbekiston · #"),
    "Sindh, Pakistan · #": ("Синд, Пакистан · #", "Sind, Pokiston · #"),
    "Second test site · same method, open data,": ("Второе тестовое место · тот же метод, открытые данные,", "Ikkinchi sinov hududi · oʻsha usul, ochiq maʼlumotlar,"),
    "not validated": ("без проверки по опорным точкам", "tayanch nuqtalar bilan tekshirilmagan"),
    "ha": ("га", "ga"), "km": ("км", "km"), "# ha": ("# га", "# ga"), "# km": ("# км", "# km"), "# dB": ("# дБ", "# dB"), "+# dB": ("+# дБ", "+# dB"), "# MB": ("# МБ", "# MB"),
    "yes": ("да", "ha"), "no": ("нет", "yoʻq"), "Close": ("Закрыть", "Yopish"), "Close popup": ("Закрыть окно", "Oynani yopish"),
    "Zoom in": ("Приблизить", "Yaqinlashtirish"), "Zoom out": ("Отдалить", "Uzoqlashtirish"),

    # ---- map controls
    "Before": ("До", "Oldin"), "After": ("После", "Keyin"), "Compare": ("Сравнить", "Solishtirish"),
    "Dimmed": ("Приглушённый", "Xira"), "Satellite": ("Спутник", "Sunʼiy yoʻldosh"), "Layers": ("Слои", "Qatlamlar"),
    "More": ("Ещё", "Yana"), "Background": ("Подложка", "Fon"), "Map view": ("Вид карты", "Xarita koʻrinishi"), "Flood event": ("Событие", "Hodisa"),
    "Click any point to see why": ("Нажмите на любую точку, чтобы узнать почему", "Sababini bilish uchun istalgan nuqtani bosing"),
    "Before · # Apr #": ("До · # апр #", "Oldin · # apr #"), "After · # May #": ("После · # мая #", "Keyin · # may #"),
    "Before · # Aug #": ("До · # авг #", "Oldin · # avg #"), "After · # Aug #": ("После · # авг #", "Keyin · # avg #"),
    "New water, confident": ("Новая вода, уверенно", "Yangi suv, ishonchli"),
    "New water": ("Новая вода", "Yangi suv"),
    "Cropland in the water": ("Пашня в воде", "Suv ostidagi ekin maydoni"),
    "Drivable roads in the water": ("Проезжие дороги в воде", "Suv ostidagi avtomobil yoʻllari"),
    "Tracks and paths in the water": ("Полевые дороги и тропы в воде", "Suv ostidagi dala yoʻllari va soʻqmoqlar"),
    "Places to check first": ("Места для первой проверки", "Birinchi tekshiriladigan joylar"),
    "Older water": ("Старая вода", "Avvalgi suv"), "Study area": ("Район исследования", "Oʻrganilgan hudud"),
    "# check points": ("# проверочных точек", "# ta tekshiruv nuqtasi"),
    "Probable water, not counted": ("Вероятная вода, не в подсчёте", "Ehtimoliy suv, hisobga kirmagan"),
    "Weak signal, not counted": ("Слабый сигнал, не в подсчёте", "Kuchsiz signal, hisobga kirmagan"),
    "Main road network": ("Основная дорожная сеть", "Asosiy yoʻl tarmogʻi"),
    "Dark = water, bright = land": ("Тёмное = вода, светлое = суша", "Qora = suv, yorugʻ = quruqlik"),
    "Water, found": ("Вода, найдена", "Suv, topilgan"), "Dry, marked as water": ("Сухо, отмечено как вода", "Quruq, suv deb belgilangan"),
    "Water, missed": ("Вода, пропущена", "Suv, oʻtkazib yuborilgan"), "Dry, marked dry": ("Сухо, отмечено сухим", "Quruq, quruq deb belgilangan"),
    "Reference unsure": ("Эталон не уверен", "Etalon noaniq"),

    # ---- overview panel
    "Priorities": ("Приоритеты", "Ustuvor joylar"), "Accuracy": ("Точность", "Aniqlik"), "Method": ("Метод", "Usul"),
    "What the flood reached": ("Что затронуло наводнение", "Toshqin nimalarga yetib bordi"),
    "#% of the study area": ("#% района исследования", "oʻrganilgan hududning #%"),
    "#% of all cropland here": ("#% всей пашни района", "hududdagi barcha ekin maydonining #%"),
    "#% of drivable roads": ("#% проезжих дорог", "avtomobil yoʻllarining #%"),
    "#%, includes field tracks and paths": ("#%, включая полевые дороги и тропы", "#%, dala yoʻllari va soʻqmoqlar bilan"),
    "All mapped roads in the water": ("Все дороги карты в воде", "Xaritadagi barcha yoʻllar suvda"),
    "estimate": ("оценка", "taxminiy"),
    "range # – # ha": ("диапазон # – # га", "oraliq # – # ga"), "range # – # km": ("диапазон # – # км", "oraliq # – # km"),
    "How sure the map is": ("Насколько карта уверена", "Xarita qanchalik ishonchli"),
    "Confident": ("Уверенно", "Ishonchli"), "Probable": ("Вероятно", "Ehtimoliy"), "Weak signal": ("Слабый сигнал", "Kuchsiz signal"),
    "counted": ("в подсчёте", "hisobda"), "not counted": ("не в подсчёте", "hisobda emas"),
    "Only the confident level is in the numbers above. The range runs from a stricter rule (# dB) to all three levels together. Click a level to show it on the map.":
        ("В цифрах выше только уровень «уверенно». Диапазон: от более строгого правила (# дБ) до всех трёх уровней вместе. Нажмите на уровень, чтобы показать его на карте.",
         "Yuqoridagi raqamlarda faqat «ishonchli» daraja bor. Oraliq: qatʼiyroq qoidadan (# dB) uchala daraja birgalikda olinganigacha. Darajani xaritada koʻrsatish uchun uni bosing."),
    "Potentially exposed": ("Потенциально затронуто", "Xavf ostida boʻlishi mumkin"),
    ", not confirmed damage. Road figures are estimates: the road map is current, not from the flood date.":
        (", это не подтверждённый ущерб. Цифры по дорогам оценочные: карта дорог современная, а не на дату наводнения.",
         ", bu tasdiqlangan zarar emas. Yoʻllar boʻyicha raqamlar taxminiy: yoʻl xaritasi hozirgi, toshqin kunidagi emas."),
    "Roads in the water": ("Дороги в воде", "Suv ostidagi yoʻllar"),
    "New water by land type": ("Новая вода по типу земли", "Yangi suv yer turi boʻyicha"),
    "Download": ("Скачать", "Yuklab olish"), "not drivable": ("не проезжая", "avtomobil yurmaydi"),
    "Cropland": ("Пашня", "Ekin maydoni"), "Grassland": ("Луга", "Oʻtloq"), "Built-up": ("Застройка", "Qurilish hududi"),
    "Bare / sparse vegetation": ("Голая земля / редкая растительность", "Yalang yer / siyrak oʻsimlik"), "Tree cover": ("Деревья", "Daraxtzor"),
    "Shrubland": ("Кустарник", "Butazor"), "Permanent water": ("Постоянная вода", "Doimiy suv"), "Herbaceous wetland": ("Травяное болото", "Oʻtli botqoq"),
    "track": ("полевая дорога", "dala yoʻli"), "unclassified": ("местная дорога", "mahalliy yoʻl"), "residential": ("улица", "koʻcha"),
    "service": ("служебный проезд", "xizmat yoʻli"), "trunk": ("магистраль", "magistral"), "secondary": ("региональная дорога", "viloyat yoʻli"),
    "tertiary": ("районная дорога", "tuman yoʻli"), "living street": ("жилая улица", "turar joy koʻchasi"), "primary": ("главная дорога", "asosiy yoʻl"),

    # ---- click on a point
    "Likely new water": ("Скорее всего новая вода", "Katta ehtimol bilan yangi suv"),
    "Water that was already there": ("Вода, которая была и раньше", "Avvaldan boʻlgan suv"),
    "Not flooded": ("Не затоплено", "Suv bosmagan"), "Outside the study area.": ("Вне района исследования.", "Oʻrganilgan hududdan tashqarida."),
    "The radar signal fell by more than # dB in both channels and is as dark as water afterwards.":
        ("Сигнал радара упал больше чем на # дБ в обоих каналах и после этого тёмный, как вода.",
         "Radar signali ikkala kanalda ham # dB dan koʻp pasaygan va shundan keyin suv kabi qora."),
    "River, canal or reservoir on the permanent water map. Not counted as flooding.":
        ("Река, канал или водохранилище на карте постоянной воды. Затоплением не считается.",
         "Doimiy suv xaritasidagi daryo, kanal yoki suv ombori. Toshqin deb hisoblanmaydi."),
    "Only one of the two radar channels looks like water. It could be shallow water or a wet irrigated field. Worth a field check.":
        ("Только один из двух каналов радара похож на воду. Это может быть мелкая вода или мокрое политое поле. Стоит проверить на месте.",
         "Radarning ikki kanalidan faqat bittasi suvga oʻxshaydi. Bu sayoz suv yoki sugʻorilgan nam dala boʻlishi mumkin. Joyida tekshirish kerak."),
    "Both channels fell, but by less than # dB. Possibly shallow or draining water.":
        ("Оба канала упали, но меньше чем на # дБ. Возможно, мелкая или уходящая вода.",
         "Ikkala kanal ham pasaygan, lekin # dB dan kam. Sayoz yoki qaytayotgan suv boʻlishi mumkin."),
    "The signal did not fall by # dB in both channels.": ("Сигнал не упал на # дБ в обоих каналах.", "Signal ikkala kanalda # dB ga pasaymagan."),
    "The signal fell, but the surface is still too bright to be open water.":
        ("Сигнал упал, но поверхность всё ещё слишком светлая для открытой воды.", "Signal pasaygan, lekin sirt ochiq suv uchun hali juda yorugʻ."),
    "It passes the signal test but the patch is too small (under # ha) or on a shoreline.":
        ("Проверку сигнала проходит, но пятно слишком маленькое (меньше # га) или на берегу.",
         "Signal sinovidan oʻtadi, lekin maydon juda kichik (# ga dan kam) yoki qirgʻoqda."),
    "Radar signal": ("Сигнал радара", "Radar signali"), "Change": ("Изменение", "Oʻzgarish"),
    "VV channel": ("Канал VV", "VV kanali"), "VH channel": ("Канал VH", "VH kanali"),
    "Land type: Cropland ·": ("Тип земли: пашня ·", "Yer turi: ekin maydoni ·"), "Land type: Built-up ·": ("Тип земли: застройка ·", "Yer turi: qurilish hududi ·"),
    "Land type: Grassland ·": ("Тип земли: луга ·", "Yer turi: oʻtloq ·"), "Land type: Permanent water ·": ("Тип земли: постоянная вода ·", "Yer turi: doimiy suv ·"),
    "Land type: Tree cover ·": ("Тип земли: деревья ·", "Yer turi: daraxtzor ·"),
    "Land type: Bare / sparse vegetation ·": ("Тип земли: голая земля ·", "Yer turi: yalang yer ·"),
    "Land type: Shrubland ·": ("Тип земли: кустарник ·", "Yer turi: butazor ·"), "Land type: Herbaceous wetland ·": ("Тип земли: болото ·", "Yer turi: botqoq ·"),
    "# km inside the water": ("# км в воде", "# km suv ichida"),
    "Drivable · estimate, road map is current, not from the flood date": ("Проезжая · оценка, карта дорог современная, не на дату наводнения", "Avtomobil yoʻli · taxminiy, yoʻl xaritasi hozirgi, toshqin kunidagi emas"),
    "Not a drivable class · estimate, road map is current, not from the flood date": ("Не проезжий класс · оценка, карта дорог современная, не на дату наводнения", "Avtomobil yurmaydigan toifa · taxminiy, yoʻl xaritasi hozirgi, toshqin kunidagi emas"),
    "trunk road": ("магистраль", "magistral yoʻl"), "secondary road": ("региональная дорога", "viloyat yoʻli"), "tertiary road": ("районная дорога", "tuman yoʻli"),
    "residential road": ("улица", "koʻcha"), "unclassified road": ("местная дорога", "mahalliy yoʻl"), "track road": ("полевая дорога", "dala yoʻli"),
    "service road": ("служебный проезд", "xizmat yoʻli"), "living_street road": ("жилая улица", "turar joy koʻchasi"), "footway road": ("пешеходная дорожка", "piyodalar yoʻlagi"),
    "trunk_link road": ("съезд с магистрали", "magistral tutashmasi"), "primary road": ("главная дорога", "asosiy yoʻl"),

    # ---- priorities and routes
    "Where to go first": ("Куда ехать в первую очередь", "Birinchi navbatda qayerga borish kerak"),
    "Printable field sheet": ("Лист для выезда (печать)", "Chop etiladigan dala varaqasi"),
    "Road": ("Дорога", "Yoʻl"), "Settlement at the water edge": ("Посёлок у кромки воды", "Suv chetidagi aholi punkti"), "Unsure zone": ("Неуверенная зона", "Noaniq hudud"),
    "## · road": ("## · дорога", "## · yoʻl"), "## · cropland": ("## · пашня", "## · ekin maydoni"), "## · settlement edge": ("## · край посёлка", "## · aholi punkti cheti"), "## · mixed": ("## · смешанное", "## · aralash"),
    "Confidence: high · FL# · #, #": ("Уверенность: высокая · FL# · #, #", "Ishonch: yuqori · FL# · #, #"),
    "Confidence: medium · FL# · #, #": ("Уверенность: средняя · FL# · #, #", "Ishonch: oʻrta · FL# · #, #"),
    "Confidence: uncertain · FL# · #, #": ("Уверенность: неуверенно · FL# · #, #", "Ishonch: noaniq · FL# · #, #"),
    "Confidence: high": ("Уверенность: высокая", "Ishonch: yuqori"), "Confidence: medium": ("Уверенность: средняя", "Ishonch: oʻrta"), "Confidence: uncertain": ("Уверенность: неуверенно", "Ishonch: noaniq"),
    "Open in a phone map ↗": ("Открыть в карте на телефоне ↗", "Telefon xaritasida ochish ↗"),
    "Contiguous flooded cropland block of # ha (ESA WorldCover # class #)": ("Сплошной массив затопленной пашни # га (ESA WorldCover #, класс #)", "Suv bosgan yaxlit ekin maydoni # ga (ESA WorldCover #, # sinf)"),
    "Settlement edge: # ha built-up within # m of flood, # ha inside footprint (WorldCover class #)":
        ("Край посёлка: # га застройки в пределах # м от воды, # га внутри контура затопления (WorldCover, класс #)",
         "Aholi punkti cheti: suvdan #2 m masofada #1 ga qurilish hududi, #3 ga toshqin konturi ichida (WorldCover, #4 sinf)"),
    "Uncertain zone of # ha: only one polarisation (VV or VH) passes the flood rule; possible wet irrigated soil or flooded vegetation":
        ("Неуверенная зона # га: правило затопления проходит только одна поляризация (VV или VH); возможно, мокрая политая почва или затопленная растительность",
         "# ga noaniq hudud: toshqin qoidasidan faqat bitta qutblanish (VV yoki VH) oʻtadi; sugʻorilgan nam tuproq yoki suv bosgan oʻsimlik boʻlishi mumkin"),
    "Route on dry roads →": ("Маршрут по сухим дорогам →", "Quruq yoʻllar boʻylab marshrut →"),
    "Driving to ##": ("Как доехать до ##", "##-joyga qanday borish"),
    "Dry route: # km": ("Сухой маршрут: # км", "Quruq marshrut: # km"),
    ", # km longer than the usual way (# km, of which # km is in mapped water). # km of the dry route is on field tracks.":
        (", на # км длиннее обычного пути (# км, из них # км в воде по карте). # км сухого маршрута идёт по полевым дорогам.",
         ", odatdagi yoʻldan # km uzun (# km, shundan # km xaritadagi suvda). Quruq marshrutning # km qismi dala yoʻllaridan oʻtadi."),
    ", # km longer than the usual way (# km, of which # km is in mapped water).":
        (", на # км длиннее обычного пути (# км, из них # км в воде по карте).", ", odatdagi yoʻldan # km uzun (# km, shundan # km xaritadagi suvda)."),
    ", the usual way stays dry. # km of the dry route is on field tracks.": (", обычный путь остаётся сухим. # км маршрута идёт по полевым дорогам.", ", odatdagi yoʻl quruq qoladi. Marshrutning # km qismi dala yoʻllaridan oʻtadi."),
    ", the usual way stays dry.": (", обычный путь остаётся сухим.", ", odatdagi yoʻl quruq qoladi."),
    "Dry roads end # m before this place.": ("Сухие дороги кончаются за # м до этого места.", "Quruq yoʻllar bu joydan # m oldin tugaydi."),
    "Drive # km on dry roads, the rest is in or beyond mapped water. Usual way: # km, # km of it in mapped water. # km of the dry route is on field tracks.":
        ("По сухим дорогам # км, дальше вода по карте или за ней. Обычный путь: # км, из них # км в воде. # км сухого маршрута идёт по полевым дорогам.",
         "Quruq yoʻllar boʻylab # km, qolgani xaritadagi suvda yoki undan narida. Odatdagi yoʻl: # km, shundan # km suvda. Quruq marshrutning # km qismi dala yoʻllaridan oʻtadi."),
    "Drive # km on dry roads, the rest is in or beyond mapped water. Usual way: # km, # km of it in mapped water.":
        ("По сухим дорогам # км, дальше вода по карте или за ней. Обычный путь: # км, из них # км в воде.",
         "Quruq yoʻllar boʻylab # km, qolgani xaritadagi suvda yoki undan narida. Odatdagi yoʻl: # km, shundan # km suvda."),
    "No road within # km": ("Нет дороги ближе # км", "# km dan yaqin yoʻl yoʻq"),
    "of this place in the road data (nearest is # m away).": ("от этого места в данных о дорогах (ближайшая в # м).", "bu joydan, yoʻl maʼlumotlarida (eng yaqini # m narida)."),
    "of this place in the road data.": ("от этого места в данных о дорогах.", "bu joydan, yoʻl maʼlumotlarida."),
    "Planning hint only. Road map is current, not from the flood date; roads in mapped water are potentially exposed, not confirmed closed; roads outside the study area are not in the data. Drag the S pin to change the start.":
        ("Только подсказка для планирования. Карта дорог современная, не на дату наводнения; дороги в воде по карте потенциально затронуты, их закрытие не подтверждено; дорог за пределами района в данных нет. Перетащите метку S, чтобы сменить точку старта.",
         "Faqat rejalashtirish uchun maslahat. Yoʻl xaritasi hozirgi, toshqin kunidagi emas; xaritadagi suv ichidagi yoʻllar xavf ostida boʻlishi mumkin, yopilgani tasdiqlanmagan; hududdan tashqaridagi yoʻllar maʼlumotlarda yoʻq. Boshlanish nuqtasini oʻzgartirish uchun S belgisini suring."),
    "Start. Drag me to another place.": ("Старт. Перетащите меня в другое место.", "Boshlanish. Meni boshqa joyga suring."),

    # ---- accuracy
    "Checked against # reference points": ("Проверка по # опорным точкам", "# ta tayanch nuqta bilan tekshiruv"),
    "Our map: water": ("Наша карта: вода", "Bizning xarita: suv"), "Our map: dry": ("Наша карта: сухо", "Bizning xarita: quruq"),
    "Really water": ("На деле вода", "Aslida suv"), "Really dry": ("На деле сухо", "Aslida quruq"),
    "found": ("найдено", "topilgan"), "missed": ("пропущено", "oʻtkazib yuborilgan"), "false alarms": ("ложных тревог", "yolgʻon signal"), "correct": ("верно", "toʻgʻri"),
    "# more points are unsure in the reference itself.": ("Ещё # точек неуверенны в самом эталоне.", "Yana # ta nuqta etalonning oʻzida noaniq."),
    "Of the # missed points, # lies in the probable level and # in the weak-signal level; # show no radar sign of water at all. No dry reference point falls in either lower level.":
        ("Из # пропущенных точек # лежит в уровне «вероятно» и # в уровне «слабый сигнал»; # вообще не показывают на радаре признаков воды. Ни одна сухая опорная точка не попала в нижние уровни.",
         "Oʻtkazib yuborilgan # ta nuqtadan # tasi «ehtimoliy» darajada va # tasi «kuchsiz signal» darajasida; # tasida radarda suv belgisi umuman yoʻq. Birorta quruq tayanch nuqta quyi darajalarga tushmagan."),
    "accuracy": ("точность", "aniqlik"), "precision": ("точность (precision)", "precision"), "recall": ("полнота", "recall"),
    "A check of # points,": ("Проверка по # точкам,", "# ta nuqta boʻyicha tekshiruv,"),
    "not an accuracy score for the whole map": ("а не оценка точности всей карты", "butun xaritaning aniqlik bahosi emas"),
    ". Settings were chosen on # separate training points; nothing was adjusted to these #.":
        (". Настройки выбраны по # отдельным учебным точкам; под эти # ничего не подгонялось.", ". Sozlamalar alohida # ta oʻquv nuqtasida tanlangan; bu # ta nuqtaga hech narsa moslashtirilmagan."),
    "Every point": ("Все точки", "Barcha nuqtalar"), "Point": ("Точка", "Nuqta"), "Reference": ("Эталон", "Etalon"), "Our map": ("Наша карта", "Bizning xarita"),
    "flooded": ("затоплено", "suv bosgan"), "non-flooded": ("не затоплено", "suv bosmagan"), "uncertain": ("неуверенно", "noaniq"),

    # ---- method
    "How new water is found": ("Как находится новая вода", "Yangi suv qanday topiladi"),
    "Radar sees smooth water as dark. A place that was bright before the breach and dark after it is probably under water.":
        ("Гладкая вода на радаре тёмная. Место, которое было светлым до прорыва и стало тёмным после, скорее всего под водой.",
         "Radar silliq suvni qora koʻradi. Toʻgʻon yorilishidan oldin yorugʻ, keyin qora boʻlgan joy katta ehtimol bilan suv ostida."),
    "Clean the images.": ("Очистить снимки.", "Tasvirlarni tozalash."),
    "A speckle filter (Lee, #×# pixels) removes radar noise.": ("Фильтр спекл-шума (Lee, #×# пикселей) убирает шум радара.", "Dogʻ-shovqin filtri (Lee, #×# piksel) radar shovqinini olib tashlaydi."),
    "Find where the signal fell.": ("Найти, где упал сигнал.", "Signal pasaygan joyni topish."),
    "After minus before must be # dB or lower, meaning the signal lost at least half its power.":
        ("«После» минус «до» должно быть # дБ или ниже: сигнал потерял не меньше половины мощности.", "«Keyin» minus «oldin» # dB yoki undan past boʻlishi kerak: signal quvvatining kamida yarmini yoʻqotgan."),
    "Check it looks like water now.": ("Проверить, что сейчас это похоже на воду.", "Hozir suvga oʻxshashini tekshirish."),
    "After the breach: VV ≤ # dB and VH ≤ # dB.": ("После прорыва: VV ≤ # дБ и VH ≤ # дБ.", "Yorilishdan keyin: VV ≤ # dB va VH ≤ # dB."),
    "Both radar channels must agree.": ("Оба канала радара должны совпасть.", "Radarning ikkala kanali mos kelishi kerak."),
    "Wet irrigated soil can fool one channel. If only one agrees, the place is marked \"probable\" and not counted.":
        ("Мокрая политая почва может обмануть один канал. Если согласен только один, место помечается «вероятно» и не считается.",
         "Sugʻorilgan nam tuproq bitta kanalni aldashi mumkin. Faqat bittasi mos kelsa, joy «ehtimoliy» deb belgilanadi va hisobga kirmaydi."),
    "Remove old water.": ("Убрать старую воду.", "Avvalgi suvni olib tashlash."),
    "Rivers, canals and the reservoir are taken out. The reservoir lost water, so its signal rose: step # never counts it.":
        ("Реки, каналы и водохранилище убираются. Водохранилище потеряло воду, его сигнал вырос: шаг # его никогда не считает.",
         "Daryolar, kanallar va suv ombori olib tashlanadi. Suv ombori suv yoʻqotgan, signali oshgan: #-qadam uni hech qachon hisoblamaydi."),
    "Drop tiny patches": ("Отбросить мелкие пятна", "Mayda dogʻlarni olib tashlash"), "under # ha.": ("меньше # га.", "# ga dan kichik."),
    "Overlay.": ("Наложить.", "Ustma-ust qoʻyish."),
    "Put the water on the cropland map and cut the roads at the water edge. Areas and lengths are measured in metres (EPSG:#).":
        ("Вода накладывается на карту пашни, дороги обрезаются по кромке воды. Площади и длины измеряются в метрах (EPSG:#).",
         "Suv ekin maydonlari xaritasiga qoʻyiladi, yoʻllar suv chetidan kesiladi. Maydon va uzunliklar metrda oʻlchanadi (EPSG:#)."),
    "How much the result depends on step #": ("Насколько результат зависит от шага #", "Natija #-qadamga qanchalik bogʻliq"),
    "Flooded area for different thresholds. # dB is the strictest value that still finds # of # flooded training points.":
        ("Площадь затопления при разных порогах. # дБ — самое строгое значение, которое ещё находит # из # затопленных учебных точек.",
         "Turli chegaralardagi toshqin maydoni. #1 dB — suv bosgan #3 ta oʻquv nuqtasidan #2 tasini hali topadigan eng qatʼiy qiymat."),
    "Flooded area for different thresholds.": ("Площадь затопления при разных порогах.", "Turli chegaralardagi toshqin maydoni."),
    "used": ("использовано", "ishlatilgan"),
    "Where it can be wrong": ("Где карта может ошибаться", "Xarita qayerda xato qilishi mumkin"),
    "Water under crops or between houses stays bright on radar and is missed.": ("Вода под посевами или между домами остаётся светлой на радаре и пропускается.", "Ekin ostidagi yoki uylar orasidagi suv radarda yorugʻ qoladi va oʻtkazib yuboriladi."),
    "A freshly irrigated smooth field can look like water.": ("Только что политое ровное поле может выглядеть как вода.", "Yangi sugʻorilgan tekis dala suvga oʻxshashi mumkin."),
    "The map shows one day. Water that had already drained is not on it.": ("Карта показывает один день. Воды, которая уже ушла, на ней нет.", "Xarita bir kunni koʻrsatadi. Allaqachon qaytgan suv unda yoʻq."),
    "The road map is current, not from the flood date.": ("Карта дорог современная, не на дату наводнения.", "Yoʻl xaritasi hozirgi, toshqin kunidagi emas."),
    "Data": ("Данные", "Maʼlumotlar"), "Settings of this run": ("Настройки этого расчёта", "Ushbu hisobning sozlamalari"),
    "Copernicus Sentinel#A radar (# Apr and # May #, same orbit), EC JRC Global Surface Water, ESA WorldCover #, OpenStreetMap roads, Sentinel# reference points. Contains modified Copernicus Sentinel data [#].":
        ("Радар Copernicus Sentinel#A (# апр и # мая #, одна орбита), EC JRC Global Surface Water, ESA WorldCover #, дороги OpenStreetMap, опорные точки Sentinel#. Содержит изменённые данные Copernicus Sentinel [#].",
         "Copernicus Sentinel#A radari (# apr va # may #, bir xil orbita), EC JRC Global Surface Water, ESA WorldCover #, OpenStreetMap yoʻllari, Sentinel# tayanch nuqtalari. Oʻzgartirilgan Copernicus Sentinel maʼlumotlarini oʻz ichiga oladi [#]."),


    # ---- one-button demo
    "▶ Show me how it works": ("▶ Показать, как это работает", "▶ Qanday ishlashini koʻrsat"), "■ Stop": ("■ Стоп", "■ Toʻxtatish"), "Stop": ("Стоп", "Toʻxtatish"),
    "The site shows by itself what it can do": ("Сайт сам покажет, что он умеет", "Sayt nimalar qila olishini oʻzi koʻrsatadi"),
    "Real Sentinel# radar, # Apr #. Bright is land, dark is water.": ("Настоящий радар Sentinel#, # апр #. Светлое — суша, тёмное — вода.", "Haqiqiy Sentinel# radari, # apr #. Yorugʻ — quruqlik, qora — suv."),
    "Real Sentinel# radar, # Aug #. Bright is land, dark is water.": ("Настоящий радар Sentinel#, # авг #. Светлое — суша, тёмное — вода.", "Haqiqiy Sentinel# radari, # avg #. Yorugʻ — quruqlik, qora — suv."),
    "The same area on # May #. New dark zones are water.": ("Тот же район # мая #. Новые тёмные зоны — вода.", "Oʻsha hudud # may # da. Yangi qora hududlar — suv."),
    "The same area on # Aug #. New dark zones are water.": ("Тот же район # авг #. Новые тёмные зоны — вода.", "Oʻsha hudud # avg # da. Yangi qora hududlar — suv."),
    "This button puts the two images side by side. Drag the divider to compare them yourself.": ("Эта кнопка ставит два снимка рядом. Двигайте разделитель и сравнивайте сами.", "Bu tugma ikki tasvirni yonma-yon qoʻyadi. Ajratgichni surib, oʻzingiz solishtiring."),
    "The flood map": ("Карта затопления", "Toshqin xaritasi"),
    "Blue is new water: # ha. Older water, such as rivers and the reservoir, is taken out.": ("Синее — новая вода: # га. Старая вода, например реки и водохранилище, убрана.", "Koʻk — yangi suv: # ga. Avvalgi suv, masalan daryolar va suv ombori, olib tashlangan."),
    "Three levels. Only the confident one is counted; # ha of probable water and # ha of weak signal are shown but left out. Click a level to see it.":
        ("Три уровня. В подсчёт идёт только «уверенно»; # га вероятной воды и # га слабого сигнала показаны, но не считаются. Нажмите на уровень, чтобы увидеть его.",
         "Uch daraja. Faqat «ishonchli» hisobga olinadi; # ga ehtimoliy suv va # ga kuchsiz signal koʻrsatiladi, lekin hisoblanmaydi. Koʻrish uchun darajani bosing."),
    "Ask any point why": ("Спросите любую точку «почему»", "Istalgan nuqtadan «nega» deb soʻrang"),
    "Click anywhere on the map: it shows the radar signal before and after, and why the point was or was not marked.": ("Нажмите в любом месте карты: она покажет сигнал радара до и после и объяснит, почему точка отмечена или нет.", "Xaritaning istalgan joyini bosing: u radar signalini oldin va keyin koʻrsatadi hamda nuqta nega belgilangan yoki belgilanmaganini tushuntiradi."),
    "Roads and fields in the water": ("Дороги и поля в воде", "Suv ostidagi yoʻllar va dalalar"),
    "Red lines are roads cut at the water edge: # km drivable. The Layers button adds cropland: # ha. Potentially exposed, not confirmed damage.":
        ("Красные линии — дороги, обрезанные по кромке воды: # км проезжих. Кнопка «Слои» добавляет пашню: # га. Потенциально затронуто, ущерб не подтверждён.",
         "Qizil chiziqlar — suv chetidan kesilgan yoʻllar: # km avtomobil yoʻli. «Qatlamlar» tugmasi ekin maydonini qoʻshadi: # ga. Xavf ostida boʻlishi mumkin, zarar tasdiqlanmagan."),
    "This tab lists # places ranked for a field team, each with a reason and coordinates.": ("На этой вкладке # мест, ранжированных для выездной группы; у каждого причина и координаты.", "Bu varaqda dala guruhi uchun tartiblangan # ta joy bor; har birining sababi va koordinatalari bor."),
    "Open a place": ("Откройте место", "Joyni oching"),
    "Click a place in the list: the map flies there and explains why it is listed.": ("Нажмите на место в списке: карта перелетит туда и объяснит, почему оно в списке.", "Roʻyxatdagi joyni bosing: xarita oʻsha yerga uchib boradi va nega roʻyxatda ekanini tushuntiradi."),
    "Route on dry roads": ("Маршрут по сухим дорогам", "Quruq yoʻllar boʻylab marshrut"),
    "This link draws a way that stays on roads outside the mapped water (green). The dotted line is the usual way.": ("Эта ссылка рисует путь по дорогам вне воды (зелёный). Пунктир — обычный путь.", "Bu havola suvdan tashqaridagi yoʻllar boʻylab yoʻlni chizadi (yashil). Nuqtali chiziq — odatdagi yoʻl."),
    "Checked honestly": ("Проверено честно", "Halol tekshirilgan"),
    "# flooded points found, # missed, # false alarms on # reference points that were never used for tuning.": ("# затопленных точек найдено, # пропущено, # ложных тревог на # опорных точках, которые не использовались для настройки.", "# ta suv bosgan nuqta topildi, # tasi oʻtkazib yuborildi, # ta yolgʻon signal — sozlashda ishlatilmagan # ta tayanch nuqtada."),
    "Three languages": ("Три языка", "Uch til"),
    "English, Russian and Uzbek: the switch is at the top right.": ("Английский, русский и узбекский: переключатель справа вверху.", "Ingliz, rus va oʻzbek: almashtirgich yuqori oʻngda."),
    "That is Mirob": ("Это Mirob", "Bu — Mirob"),
    "Now try it yourself: click any point, open a place, or switch the language at the top.": ("Теперь попробуйте сами: нажмите на любую точку, откройте место или смените язык вверху.", "Endi oʻzingiz sinab koʻring: istalgan nuqtani bosing, joyni oching yoki yuqorida tilni almashtiring."),
    "Play again": ("Ещё раз", "Yana bir bor"), "Explore": ("Смотреть самому", "Oʻzim koʻraman"),

    # ---- 3D page: places and the 30-second story
    "# places to check first": ("# мест для первой проверки", "Birinchi tekshiriladigan # ta joy"),
    "#, # · confidence high. Potentially exposed, not confirmed damage.": ("#, # · уверенность высокая. Потенциально затронуто, ущерб не подтверждён.", "#, # · ishonch yuqori. Xavf ostida boʻlishi mumkin, zarar tasdiqlanmagan."),
    "#, # · confidence medium. Potentially exposed, not confirmed damage.": ("#, # · уверенность средняя. Потенциально затронуто, ущерб не подтверждён.", "#, # · ishonch oʻrta. Xavf ostida boʻlishi mumkin, zarar tasdiqlanmagan."),
    "#, # · confidence uncertain. Potentially exposed, not confirmed damage.": ("#, # · неуверенно. Потенциально затронуто, ущерб не подтверждён.", "#, # · noaniq. Xavf ostida boʻlishi mumkin, zarar tasdiqlanmagan."),
    "Place # · Road": ("Место # · Дорога", "#-joy · Yoʻl"), "Place # · Cropland": ("Место # · Пашня", "#-joy · Ekin maydoni"),
    "Place # · Settlement at the water edge": ("Место # · Посёлок у кромки воды", "#-joy · Suv chetidagi aholi punkti"), "Place # · Unsure zone": ("Место # · Неуверенная зона", "#-joy · Noaniq hudud"),
    "Next →": ("Далее →", "Keyingi →"), "Overview ↺": ("Обзор ↺", "Umumiy ↺"), "Flood": ("Вода", "Toshqin"),
    "Detection": ("Обнаружение", "Aniqlash"), "Exposure": ("Что затронуто", "Taʼsir ostida"), "Roads": ("Дороги", "Yoʻllar"),
    "A place is marked when the signal lost at least half its power in both radar channels.": ("Место отмечается, когда сигнал потерял не меньше половины мощности в обоих каналах радара.", "Signal radarning ikkala kanalida quvvatining kamida yarmini yoʻqotgan joy belgilanadi."),
    "Only the part of each road inside the water is counted. The road map is current, so this is an estimate.": ("Считается только часть каждой дороги внутри воды. Карта дорог современная, поэтому это оценка.", "Har bir yoʻlning faqat suv ichidagi qismi hisoblanadi. Yoʻl xaritasi hozirgi, shuning uchun bu taxminiy."),
    "Ranked by what is at stake. Each has a reason and coordinates on the field sheet.": ("Ранжированы по важности. У каждого причина и координаты в листе для выезда.", "Ahamiyati boʻyicha tartiblangan. Har birining sababi va koordinatalari dala varaqasida."),
    "Real Sentinel# radar. Rough, dry fields send the signal back and look bright.": ("Настоящий радар Sentinel#. Неровные сухие поля отражают сигнал обратно и выглядят светлыми.", "Haqiqiy Sentinel# radari. Notekis quruq dalalar signalni qaytaradi va yorugʻ koʻrinadi."),
    "Same satellite, same orbit. Smooth water reflects the radar away, so it turns dark.": ("Тот же спутник, та же орбита. Гладкая вода отражает сигнал в сторону, поэтому темнеет.", "Oʻsha sunʼiy yoʻldosh, oʻsha orbita. Silliq suv signalni chetga qaytaradi, shuning uchun qorayadi."),
    "Roads cut at the water edge": ("Дороги обрезаны по кромке воды", "Yoʻllar suv chetidan kesilgan"),
    "The radar is put away. The water is laid over a cropland map of the same area.": ("Радар убран. Вода наложена на карту пашни того же района.", "Radar olib qoʻyildi. Suv oʻsha hududning ekin maydonlari xaritasi ustiga qoʻyildi."),
    "What is inside the water": ("Что внутри воды", "Suv ichida nima bor"), "drivable roads in the water": ("проезжие дороги в воде", "suv ostidagi avtomobil yoʻllari"),
    "Uncertain zone of # ha: only one polarisation (VV or VH) passes the flood rule": ("Неуверенная зона # га: правило затопления проходит только одна поляризация (VV или VH)", "# ga noaniq hudud: toshqin qoidasidan faqat bitta qutblanish (VV yoki VH) oʻtadi"),
    "■ Stop": ("■ Стоп", "■ Toʻxtatish"),
    "Drag to move, right-drag to turn and tilt. Step through the places a field team should check first.": ("Тяните, чтобы двигать; правой кнопкой — поворот и наклон. Пройдите по местам, которые группе стоит проверить первыми.", "Surish uchun torting; oʻng tugma bilan — burish va egish. Guruh birinchi tekshirishi kerak boʻlgan joylarni birma-bir koʻring."),
    # ---- second site, labels read by screen readers, picture descriptions
    "Copernicus Sentinel#A radar (# Aug # and # Aug #, same orbit; Sentinel#A IW GRD calibrated to sigma# (not terrain-corrected gamma#)), ESA WorldCover # v#, OpenStreetMap via Overpass API (current map). No reference points exist for this site. Contains modified Copernicus Sentinel data [#].":
        ("Радар Copernicus Sentinel#A (# авг # и # авг #, одна орбита; Sentinel#A IW GRD, калибровка в sigma#, без поправки на рельеф до gamma#), ESA WorldCover # v#, дороги OpenStreetMap через Overpass API (современная карта). Опорных точек для этого места нет. Содержит изменённые данные Copernicus Sentinel [#].",
         "Copernicus Sentinel#A radari (# avg # va # avg #, bir xil orbita; Sentinel#A IW GRD, sigma# ga kalibrlangan, relyef boʻyicha gamma# ga tuzatilmagan), ESA WorldCover # v#, OpenStreetMap yoʻllari Overpass API orqali (hozirgi xarita). Bu hudud uchun tayanch nuqtalar yoʻq. Oʻzgartirilgan Copernicus Sentinel maʼlumotlarini oʻz ichiga oladi [#]."),
    "Main": ("Главное меню", "Asosiy menyu"), "Map": ("Карта", "Xarita"), "Picture": ("Картинка", "Tasvir"), "Map marker": ("Метка на карте", "Xaritadagi belgi"), "Language": ("Язык", "Til"),
    "Reset bearing to north": ("Повернуть на север", "Shimolga burish"), "Toggle attribution": ("Показать источники", "Manbalarni koʻrsatish"),
    "A JavaScript library for interactive maps": ("Библиотека JavaScript для интерактивных карт", "Interaktiv xaritalar uchun JavaScript kutubxonasi"),
    "Closer view: flood water in blue and the roads inside it in red.": ("Крупнее: вода синим, дороги внутри неё красным.", "Yaqinroq: suv koʻk, uning ichidagi yoʻllar qizil rangda."),
    "Radar image, # April #: bright fields everywhere.": ("Радарный снимок, # апреля #: везде светлые поля.", "Radar tasviri, # aprel #: hamma yerda yorugʻ dalalar."),
    "Radar image, # May #: a large dark flooded area on the right.": ("Радарный снимок, # мая #: справа большая тёмная затопленная зона.", "Radar tasviri, # may #: oʻngda katta qora suv bosgan hudud."),
    "Slide to compare the radar image before and after the breach": ("Двигайте, чтобы сравнить радарный снимок до и после прорыва", "Yorilishdan oldingi va keyingi radar tasvirini solishtirish uchun suring"),
    "The Mirob flood map with numbered priority places.": ("Карта затопления Mirob с пронумерованными приоритетными местами.", "Raqamlangan ustuvor joylar bilan Mirob toshqin xaritasi."),
    "· Nexora Studio · Uzspace Hackathon # ·": ("· Nexora Studio · Uzspace Hackathon # ·", "· Nexora Studio · Uzspace Hackathon # ·"),
    "Loading the list…": ("Загрузка списка…", "Roʻyxat yuklanmoqda…"), "Reading…": ("Читаю…", "Oʻqilmoqda…"), "Could not load the data for this point.": ("Не удалось загрузить данные для этой точки.", "Bu nuqta uchun maʼlumotlarni yuklab boʻlmadi."),
    # ---- tour
    "Real radar images": ("Настоящие радарные снимки", "Haqiqiy radar tasvirlari"),
    "This is the satellite radar picture from # April #, before the dam broke. Bright is land, dark is water.":
        ("Это спутниковый радарный снимок от # апреля #, до прорыва дамбы. Светлое — суша, тёмное — вода.", "Bu # aprel # dagi, toʻgʻon yorilishidan oldingi sunʼiy yoʻldosh radar tasviri. Yorugʻ — quruqlik, qora — suv."),
    "Four days after the breach": ("Через четыре дня после прорыва", "Yorilishdan toʻrt kun keyin"),
    "The same area on # May #. The new dark zone in the upper right is flood water.": ("Тот же район # мая #. Новая тёмная зона справа вверху — вода наводнения.", "Oʻsha hudud # may # da. Yuqori oʻngdagi yangi qora hudud — toshqin suvi."),
    "Blue is new water": ("Синее — новая вода", "Koʻk — yangi suv"),
    "Mirob marks water that was not there before. Click anywhere on the map to see why a point was, or was not, marked.":
        ("Mirob отмечает воду, которой раньше не было. Нажмите в любом месте карты, чтобы узнать, почему точка отмечена или нет.", "Mirob avval boʻlmagan suvni belgilaydi. Nuqta nega belgilangan yoki belgilanmaganini bilish uchun xaritaning istalgan joyini bosing."),
    "Numbered pins are places ranked for field checks. The list is on the right: click one to fly there.":
        ("Метки с номерами — места, ранжированные для проверки на месте. Список справа: нажмите, чтобы перейти.", "Raqamli belgilar — joyida tekshirish uchun tartiblangan joylar. Roʻyxat oʻngda: oʻtish uchun bosing."),
    "Skip": ("Пропустить", "Oʻtkazib yuborish"), "Next": ("Далее", "Keyingi"), "Done": ("Готово", "Tayyor"),

    # ---- landing page
    "See where the water went after the dam broke": ("Посмотрите, куда ушла вода после прорыва дамбы", "Toʻgʻon yorilgach suv qayerga ketganini koʻring"),
    "Mirob compares two real satellite radar images and maps the new water, the fields and roads inside it, and the places a field team should check first.":
        ("Mirob сравнивает два настоящих спутниковых радарных снимка и наносит на карту новую воду, поля и дороги внутри неё и места, которые выездной группе стоит проверить первыми.",
         "Mirob ikkita haqiqiy sunʼiy yoʻldosh radar tasvirini solishtiradi va yangi suvni, uning ichidagi dalalar va yoʻllarni hamda dala guruhi birinchi tekshirishi kerak boʻlgan joylarni xaritaga tushiradi."),
    "▶ Watch the #-second story": ("▶ Смотреть #-секундную историю", "▶ # soniyalik hikoyani koʻrish"),
    "Background film is illustrative and AI-generated. Every map and number on this site comes from real satellite data.":
        ("Фоновое видео иллюстративное и создано ИИ. Все карты и цифры на сайте получены из настоящих спутниковых данных.", "Fondagi video koʻrgazmali va sunʼiy intellekt yaratgan. Saytdagi barcha xarita va raqamlar haqiqiy sunʼiy yoʻldosh maʼlumotlaridan olingan."),
    "How it works": ("Как это работает", "Bu qanday ishlaydi"),
    "From two radar images to a flood map": ("От двух радарных снимков к карте затопления", "Ikki radar tasviridan toshqin xaritasigacha"),
    "Scroll slowly. The picture follows your scroll and shows the real Sentinel# data, # km across.": ("Листайте медленно. Картинка следует за прокруткой и показывает настоящие данные Sentinel#, # км в ширину.", "Sekin aylantiring. Rasm aylantirishga ergashadi va haqiqiy Sentinel# maʼlumotlarini koʻrsatadi, kengligi # km."),
    "# · Before": ("# · До", "# · Oldin"), "# · After": ("# · После", "# · Keyin"), "# · New water": ("# · Новая вода", "# · Yangi suv"), "# · Impact": ("# · Последствия", "# · Taʼsir"), "# · Decision": ("# · Решение", "# · Qaror"),
    "Impact": ("Последствия", "Taʼsir"), "Decision": ("Решение", "Qaror"),
    "Eight days before the breach": ("За восемь дней до прорыва", "Yorilishdan sakkiz kun oldin"),
    "Radar sends its own signal and listens for the echo, so it sees through cloud and at night. Rough ground such as fields sends a lot back and looks bright.":
        ("Радар сам посылает сигнал и слушает эхо, поэтому видит сквозь облака и ночью. Неровная земля, например поля, отражает много и выглядит светлой.",
         "Radar oʻzi signal yuboradi va aks-sadoni tinglaydi, shuning uchun bulut orqali va tunda ham koʻradi. Dalalar kabi notekis yer koʻp qaytaradi va yorugʻ koʻrinadi."),
    "Same satellite, same orbit. Smooth water reflects the signal away like a mirror, so it looks dark. A large dark zone has appeared in the east.":
        ("Тот же спутник, та же орбита. Гладкая вода отражает сигнал в сторону, как зеркало, поэтому выглядит тёмной. На востоке появилась большая тёмная зона.",
         "Oʻsha sunʼiy yoʻldosh, oʻsha orbita. Silliq suv signalni koʻzgu kabi chetga qaytaradi, shuning uchun qora koʻrinadi. Sharqda katta qora hudud paydo boʻldi."),
    "Keep only what turned dark": ("Оставить только то, что потемнело", "Faqat qoraygan joylarni qoldirish"),
    "A place is marked when the signal lost at least half its power and it now looks like water in both radar channels. Rivers, canals and the reservoir, which were already water, are removed.":
        ("Место отмечается, когда сигнал потерял не меньше половины мощности и теперь похож на воду в обоих каналах радара. Реки, каналы и водохранилище, которые и так были водой, убираются.",
         "Signal quvvatining kamida yarmini yoʻqotgan va endi radarning ikkala kanalida suvga oʻxshagan joy belgilanadi. Avvaldan suv boʻlgan daryolar, kanallar va suv ombori olib tashlanadi."),
    "Measure what is inside": ("Измерить, что внутри", "Ichida nima borligini oʻlchash"),
    "The water is laid over a cropland map and a road map. Roads are cut at the water edge and only the part inside is counted. The places with the most at stake become a ranked list for a field team.":
        ("Вода накладывается на карту пашни и карту дорог. Дороги обрезаются по кромке воды, считается только часть внутри. Места, где на кону больше всего, становятся ранжированным списком для выездной группы.",
         "Suv ekin maydonlari va yoʻllar xaritasi ustiga qoʻyiladi. Yoʻllar suv chetidan kesiladi va faqat ichidagi qismi hisoblanadi. Eng koʻp xavf ostidagi joylar dala guruhi uchun tartiblangan roʻyxatga aylanadi."),
    "Turn it into a list someone can act on": ("Превратить в список, по которому можно действовать", "Amal qilish mumkin boʻlgan roʻyxatga aylantirish"),
    "Everything goes into one map: the water, the fields and roads inside it, and numbered places ranked for a field team. Each place has a reason and coordinates.":
        ("Всё попадает на одну карту: вода, поля и дороги внутри неё и пронумерованные места, ранжированные для выездной группы. У каждого места есть причина и координаты.",
         "Hammasi bitta xaritaga tushadi: suv, uning ichidagi dalalar va yoʻllar hamda dala guruhi uchun tartiblangan raqamli joylar. Har bir joyning sababi va koordinatalari bor."),
    "Full method and settings": ("Полный метод и настройки", "Toʻliq usul va sozlamalar"),
    "New water · mapped": ("Новая вода · на карте", "Yangi suv · xaritada"),
    "Closer view · roads inside the water": ("Крупнее · дороги внутри воды", "Yaqinroq · suv ichidagi yoʻllar"),
    "The flood map · ranked places": ("Карта затопления · ранжированные места", "Toshqin xaritasi · tartiblangan joylar"),
    "Check it with your own eyes": ("Проверьте своими глазами", "Oʻz koʻzingiz bilan tekshiring"),
    "Drag across the picture. Dark is water, bright is land.": ("Проведите по картинке. Тёмное — вода, светлое — суша.", "Rasm ustida suring. Qora — suv, yorugʻ — quruqlik."),
    "Show mapped water": ("Показать воду с карты", "Xaritadagi suvni koʻrsatish"),
    "Do the same on the full map": ("То же на полной карте", "Xuddi shuni toʻliq xaritada"),
    "How the map was checked": ("Как проверяли карту", "Xarita qanday tekshirilgan"),
    "Where a team should go first": ("Куда группе ехать в первую очередь", "Guruh birinchi qayerga borishi kerak"),
    "places, ranked by what is at stake.": ("мест, по важности.", "ta joy, ahamiyati boʻyicha."),
    "Print the field sheet": ("Распечатать лист для выезда", "Dala varaqasini chop etish"), "See them on the map": ("Показать на карте", "Xaritada koʻrish"),
    "The field sheet is one page: every place with its coordinates, the reason it is listed and a link that opens it in a phone map.":
        ("Лист для выезда — одна страница: каждое место с координатами, причиной и ссылкой, которая открывает его в карте на телефоне.",
         "Dala varaqasi — bir sahifa: har bir joy koordinatalari, sababi va uni telefon xaritasida ochadigan havola bilan."),
    "A mirob knows where the water flows.": ("Мираб знает, куда течёт вода.", "Mirob suv qayerga oqishini biladi."),
    "Now you can too.": ("Теперь знаете и вы.", "Endi siz ham bilasiz."),
    "Code and method on GitHub": ("Код и метод на GitHub", "Kod va usul GitHub’da"),
    "new water": ("новая вода", "yangi suv"), "cropland in the water": ("пашня в воде", "suv ostidagi ekin maydoni"),
    "drivable roads in the water (estimate)": ("проезжие дороги в воде (оценка)", "suv ostidagi avtomobil yoʻllari (taxminiy)"),
    "Contains modified Copernicus Sentinel data [#] · ESA WorldCover # · EC JRC Global Surface Water · OpenStreetMap contributors.":
        ("Содержит изменённые данные Copernicus Sentinel [#] · ESA WorldCover # · EC JRC Global Surface Water · участники OpenStreetMap.", "Oʻzgartirilgan Copernicus Sentinel maʼlumotlarini oʻz ichiga oladi [#] · ESA WorldCover # · EC JRC Global Surface Water · OpenStreetMap ishtirokchilari."),
    "AI disclosure: the two background films (Higgsfield, Seedance #) and the logo mark (Recraft V#) are AI-generated and illustrative. No satellite image, map or number on this site is AI-generated.":
        ("Об использовании ИИ: два фоновых видео (Higgsfield, Seedance #) и логотип (Recraft V#) созданы ИИ и служат иллюстрацией. Ни один спутниковый снимок, карта или цифра на сайте не созданы ИИ.",
         "Sunʼiy intellekt haqida: ikkita fon videosi (Higgsfield, Seedance #) va logotip (Recraft V#) sunʼiy intellekt yaratgan va koʻrgazmali. Saytdagi birorta sunʼiy yoʻldosh tasviri, xarita yoki raqam sunʼiy intellekt tomonidan yaratilmagan."),
    "Radar image, # April #.": ("Радарный снимок, # апреля #.", "Radar tasviri, # aprel #."), "Radar image, # May #.": ("Радарный снимок, # мая #.", "Radar tasviri, # may #."),
    "Radar before": ("Радар до", "Radar oldin"), "Radar after": ("Радар после", "Radar keyin"),

    # ---- field sheet and 3D page
    "Field sheet: places to check first": ("Лист для выезда: места для первой проверки", "Dala varaqasi: birinchi tekshiriladigan joylar"),
    "Sardoba dam breach, # May # · water mapped from Sentinel# radar of # May # · Mirob, Nexora Studio": ("Прорыв Сардобинской дамбы, # мая # · вода по радару Sentinel# от # мая # · Mirob, Nexora Studio", "Sardoba toʻgʻoni yorilishi, # may # · suv Sentinel# radarining # may # dagi tasviridan · Mirob, Nexora Studio"),
    "Print or save as PDF": ("Печать или сохранить в PDF", "Chop etish yoki PDF saqlash"), "Download CSV": ("Скачать CSV", "CSV yuklab olish"), "← Back": ("← Назад", "← Orqaga"),
    "Read before going.": ("Прочитайте перед выездом.", "Yoʻlga chiqishdan oldin oʻqing."),
    "These places are": ("Эти места", "Bu joylar"), "potentially exposed": ("потенциально затронуты", "xavf ostida boʻlishi mumkin"),
    "to water according to a satellite image taken four days after the breach. The image cannot confirm damage, depth or a closed road, and water may have moved since. Road lines come from today's OpenStreetMap, not from May #.":
        ("водой по спутниковому снимку, сделанному через четыре дня после прорыва. Снимок не подтверждает ущерб, глубину или закрытие дороги, а вода с тех пор могла сместиться. Линии дорог взяты из сегодняшней OpenStreetMap, не из мая #.",
         "— toʻgʻon yorilishidan toʻrt kun keyin olingan sunʼiy yoʻldosh tasviriga koʻra. Tasvir zararni, chuqurlikni yoki yoʻl yopilganini tasdiqlay olmaydi, suv esa oʻshandan beri siljigan boʻlishi mumkin. Yoʻl chiziqlari bugungi OpenStreetMap’dan, # yil mayidan emas."),
    "What": ("Что", "Nima"), "Why it is listed": ("Почему в списке", "Nega roʻyxatda"), "Coordinates (WGS #)": ("Координаты (WGS #)", "Koordinatalar (WGS #)"), "Checked": ("Проверено", "Tekshirildi"),
    "places on this sheet": ("мест на этом листе", "ta joy ushbu varaqada"),
    "On a phone, tap the coordinates to open the place in a map app. Ranking uses road class and length inside the water, cropland area, and distance to settlements; the full rule is in the README of the repository. Contains modified Copernicus Sentinel data [#].":
        ("На телефоне нажмите на координаты, чтобы открыть место в приложении карт. Ранжирование учитывает класс дороги и длину в воде, площадь пашни и расстояние до посёлков; полное правило в README репозитория. Содержит изменённые данные Copernicus Sentinel [#].",
         "Telefonda joyni xarita ilovasida ochish uchun koordinatalarni bosing. Tartiblashda yoʻl toifasi va suv ichidagi uzunligi, ekin maydoni va aholi punktlarigacha masofa hisobga olinadi; toʻliq qoida repozitoriyning README faylida. Oʻzgartirilgan Copernicus Sentinel maʼlumotlarini oʻz ichiga oladi [#]."),
    "Before the flood": ("До наводнения", "Toshqindan oldin"), "After the flood": ("После наводнения", "Toshqindan keyin"),
    "to water according to one satellite image. The image cannot confirm damage, depth or a closed road, and water may have moved since. Road lines come from today's OpenStreetMap, not from the flood date.":
        ("водой по одному спутниковому снимку. Снимок не подтверждает ущерб, глубину или закрытие дороги, а вода с тех пор могла сместиться. Линии дорог взяты из сегодняшней OpenStreetMap, не на дату наводнения.",
         "— bitta sunʼiy yoʻldosh tasviriga koʻra. Tasvir zararni, chuqurlikni yoki yoʻl yopilganini tasdiqlay olmaydi, suv esa oʻshandan beri siljigan boʻlishi mumkin. Yoʻl chiziqlari bugungi OpenStreetMap’dan, toshqin kunidagi emas."),
    "This site has no reference points, so the map is not validated.": ("Для этого места нет опорных точек, карта не проверена.", "Bu hudud uchun tayanch nuqtalar yoʻq, xarita tekshirilmagan."),
    "Sindh, Pakistan · Monsoon floods, August # · water mapped from Sentinel# radar of # August # · Mirob, Nexora Studio": ("Синд, Пакистан · муссонные наводнения, август # · вода по радару Sentinel# от # августа # · Mirob, Nexora Studio", "Sind, Pokiston · musson toshqinlari, avgust # · suv Sentinel# radarining # avgust # dagi tasviridan · Mirob, Nexora Studio"),
    "# August #": ("# августа #", "# avgust #"), "# April #": ("# апреля #", "# aprel #"), "# May #": ("# мая #", "# may #"),
    "Sentinel# · # August → # August #": ("Sentinel# · # августа → # августа #", "Sentinel# · # avgust → # avgust #"),
    "The flood, seen from the south": ("Наводнение, вид с юга", "Toshqin, janubdan koʻrinish"),
    "Press Play for the #-second story, or step through the places a field team should check first.": ("Нажмите Play, чтобы посмотреть #-секундную историю, или пройдите по местам, которые группе стоит проверить первыми.", "# soniyalik hikoyani koʻrish uchun Play tugmasini bosing yoki guruh birinchi tekshirishi kerak boʻlgan joylarni birma-bir koʻring."),
    "▶ Play": ("▶ Смотреть", "▶ Koʻrish"), "Start →": ("Начать →", "Boshlash →"),
    "The raised height of the water is for display only. It is not water depth.": ("Приподнятая высота воды — только для показа. Это не глубина воды.", "Suvning koʻtarilgan balandligi faqat koʻrsatish uchun. Bu suv chuqurligi emas."),
    "Esri World Imagery · Contains modified Copernicus Sentinel data [#] · OpenStreetMap contributors": ("Esri World Imagery · Содержит изменённые данные Copernicus Sentinel [#] · участники OpenStreetMap", "Esri World Imagery · Oʻzgartirilgan Copernicus Sentinel maʼlumotlari [#] · OpenStreetMap ishtirokchilari"),
}

# Phrases that carry a road name or number: matched as patterns. \\1, \\2 ... are the captured parts.
RULES = [
    (r"^(\w+) road (.+): ([\d.]+) km inside mapped flood footprint$",
     r"Дорога \2 (\1): \3 км внутри контура затопления", r"\2 yoʻli (\1): \3 km toshqin konturi ichida"),
    (r"^(\w+) road (.+): ([\d.]+) km inside mapped flood footprint; check passability and crossings$",
     r"Дорога \2 (\1): \3 км внутри контура затопления; проверить проезд и переезды",
     r"\2 yoʻli (\1): \3 km toshqin konturi ichida; oʻtish mumkinligini va kesishmalarni tekshirish"),
]


def main() -> None:
    docs = Path(__file__).resolve().parents[1] / "docs"
    for i, lang in enumerate(("ru", "uz")):
        words = {en: pair[i] for en, pair in W.items()}
        rules = [[pattern, repl[i].replace("\\", "$")] for pattern, *repl in RULES]
        (docs / f"i18n.{lang}.js").write_text(
            "// Written by src/i18n_words.py. Do not edit by hand.\nwindow.I18N = window.I18N || {};\n"
            f"window.I18N.{lang} = {json.dumps(words, ensure_ascii=False, indent=0)};\n"
            f"window.I18N_RULES = window.I18N_RULES || {{}};\nwindow.I18N_RULES.{lang} = {json.dumps(rules, ensure_ascii=False)};\n")
    print(len(W), "phrases,", len(RULES), "patterns")


if __name__ == "__main__":
    main()
