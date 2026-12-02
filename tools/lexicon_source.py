"""Curated pedagogical database of French conjugation patterns, verb families, and A1-C1 lemmas.

Maintains clear separation between:
1. Conjugation Pattern metadata (grammatical group, difficulty, rule notes)
2. Verb Families & Lemmas (morphological root families, CEFR levels A1-C1, Chinese glosses, auxiliary & pronominal traits)
"""

# Group codes:
#   "aux" : 助动词 (être / avoir)
#   "g1"  : 第一组 (-er 规则与拼写微变)
#   "g2"  : 第二组 (-ir / -issons)
#   "g3"  : 第三组 (不规则 -ir / -oir / -re / aller)
#
# Difficulty codes:
#   1 : 规则动词 (标准第一组、第二组)
#   2 : 特殊变化 (第一组正字法/重音变化、规则第三组 -dre/-rompre/-battre 等)
#   3 : 高度不规则 (多词干交替、特殊过去分词、特殊虚拟式/将来时词干等)
#
# Verb tuple/dict specification inside each family:
#   (verb_lemma, zh_meaning, cefr_level[, options_dict_or_aux_str])
#   If verb_lemma starts with "se " or "s'", it is automatically parsed as pronominal
#   with aux="être" and pp_agree=True (unless overridden in options dict, e.g. {"pp_agree": False}).

PATTERNS_SPEC = [
    # ==================== 助动词 (Auxiliaires) ====================
    {
        "id": "ETRE",
        "name": "être 型（助动词 / 系动词）",
        "group": "aux",
        "difficulty": 3,
        "rule": "完全不规则：现在时 suis/es/est/sommes/êtes/sont；未完成过去时词干 ét-；将来时 ser-；虚拟式 sois/soyons；过去分词 été（永不配合）。",
        "families": [
            ("être 核心家族", "系动词与存在核心词", [
                ("être", "是；存在；处于", "A1"),
            ]),
        ],
    },
    {
        "id": "AVOIR",
        "name": "avoir 型（助动词 / 拥有）",
        "group": "aux",
        "difficulty": 3,
        "rule": "完全不规则：现在时 ai/as/a/avons/avez/ont；未完成过去时 av-；将来时 aur-；虚拟式 aie/ayons/aient；过去分词 eu。",
        "families": [
            ("avoir 核心家族", "拥有与复合时态核心助动词", [
                ("avoir", "有；拥有", "A1"),
            ]),
        ],
    },

    # ==================== 第一组 -er：标准规则 ====================
    {
        "id": "ER_STD",
        "name": "第一组 -er（标准规则 parler）",
        "group": "g1",
        "difficulty": 1,
        "rule": "去掉 -er 加标准词尾：现在时 -e, -es, -e, -ons, -ez, -ent；过去分词 -é；将来时以完整不定式为词干。",
        "families": [
            ("parler 家族（言语表达）", "基础交流动词", [
                ("parler", "说话；讲（语言）", "A1"),
                ("raconter", "讲述；叙述", "A2"),
                ("compter", "数数；打算；重要", "A2"),
            ]),
            ("porter 家族（词根 -port- 携带/运送）", "拉丁词根 port- 派生家族", [
                ("porter", "穿戴；携带；承担", "A1"),
                ("apporter", "带来（物品）", "A2"),
                ("emporter", "带走（物品）", "A2"),
                ("rapporter", "带回；汇报；带来收益", "B1"),
                ("supporter", "承受；忍受；支持", "B1"),
                ("comporter", "包含；具有", "B2"),
                ("exporter", "出口；输出", "B2"),
            ]),
            ("poser 家族（词根 -pos- 放置/提出）", "高频学术与日常派生家族", [
                ("poser", "放置；提出（问题）", "A2"),
                ("proposer", "提议；建议", "A2"),
                ("composer", "组成；创作；拨号", "B1"),
                ("déposer", "放下；寄存；提交", "B1"),
                ("imposer", "强加；征收；使敬畏", "B2"),
                ("opposer", "使对立；反驳", "B2"),
                ("supposer", "假设；推测", "B1"),
                ("exposer", "展示；阐述；使暴露", "B2"),
                ("reposer", "重新放；使休息", "A2"),
                ("se reposer", "休息", "A1"),
            ]),
            ("donner 家族（词根 -don- 给予）", "给予与宽恕派生家族", [
                ("donner", "给；赠送", "A1"),
                ("pardonner", "原谅；宽恕", "A2"),
                ("abandonner", "放弃；抛弃", "B1"),
                ("ordonner", "命令；整理", "B2"),
            ]),
            ("garder / regarder 家族（注视/看守）", "词根 gard- 派生家族", [
                ("regarder", "看；注视", "A1"),
                ("garder", "保留；看管；照看", "A2"),
                ("sauvegarder", "保护；备份", "B2"),
            ]),
            ("chercher / trouver 家族（寻找与发现）", "日常高频动作家族", [
                ("chercher", "寻找", "A1"),
                ("rechercher", "深入研究；搜寻", "B1"),
                ("trouver", "找到；觉得", "A1"),
                ("retrouver", "重逢；找回", "A2"),
                ("se trouver", "位于；处于", "A2"),
            ]),
            ("penser / passer 家族（思考与经过）", "日常高频动词", [
                ("penser", "想；认为", "A1"),
                ("repenser", "重新思考", "B1"),
                ("passer", "经过；度过；递给", "A1"),
                ("dépasser", "超过；超越", "B1"),
                ("se passer", "发生；流逝", "A2"),
            ]),
            ("montrer 家族（展示与证明）", "词根 montr- 派生家族", [
                ("montrer", "展示；指出", "A1"),
                ("démontrer", "证明；论证", "B2"),
                ("surmonter", "克服；战胜", "B2"),
            ]),
            ("tourner 家族（转动与返回）", "词根 tourn- 派生家族", [
                ("tourner", "转动；转弯；拍摄", "A2"),
                ("retourner", "返回；翻转", "A2", "être"),
                ("détourner", "使转向；挪用；转移", "B2"),
            ]),
            ("aimer / travailler / habiter 家族（日常起居）", "A1 核心生活第一组动词", [
                ("aimer", "爱；喜欢", "A1"),
                ("travailler", "工作；学习", "A1"),
                ("habiter", "居住", "A1"),
                ("écouter", "听；倾听", "A1"),
                ("demander", "询问；请求", "A1"),
                ("jouer", "玩耍；演奏；扮演", "A1"),
                ("préparer", "准备", "A1"),
                ("continuer", "继续", "A2"),
            ]),
            ("entrer / arriver / rester / tomber 家族（être 移动状态）", "使用 être 作助动词的第一组不及物动词", [
                ("arriver", "到达；发生", "A1", "être"),
                ("entrer", "进入", "A1", "être"),
                ("rentrer", "回家；返回；重新进入", "A1", "être"),
                ("rester", "停留；保持", "A1", "être"),
                ("tomber", "跌倒；落下", "A2", "être"),
                ("retomber", "再次落下；重陷", "B2", "être"),
                ("monter", "登上；上去", "A1", "être"),
            ]),
            ("se coucher / s'habiller 家族（日常代词式 -er）", "常见自反代词式第一组动词", [
                ("se coucher", "上床睡觉；躺下", "A1"),
                ("s'habiller", "穿衣服", "A1"),
                ("se réveiller", "醒来", "A1"),
                ("s'arrêter", "停下；停止", "A2"),
                ("se dépêcher", "赶快；抓紧", "A2"),
                ("se tromper", "弄错；犯错", "A2"),
            ]),
        ],
    },

    # ==================== 第一组 -er：正字法与词干重音微变 ====================
    {
        "id": "GER",
        "name": "-ger 型（g 后接 a/o 加 e：mangeons）",
        "group": "g1",
        "difficulty": 2,
        "rule": "为保持软音 [ʒ]，在 a 和 o 前写作 ge：nous mangeons，je mangeais（未完成过去时）。",
        "families": [
            ("manger / partager 家族（日常 -ger）", "高频 -ger 动词", [
                ("manger", "吃", "A1"),
                ("voyager", "旅行", "A1"),
                ("nager", "游泳", "A2"),
                ("partager", "分享；分担", "A2"),
            ]),
            ("changer 家族（改变与交换）", "词根 chang- 家族", [
                ("changer", "改变；更换", "A2"),
                ("échanger", "交换；交流", "B1"),
            ]),
            ("juger / diriger / exiger 家族（治理与判断）", "进阶书面与社会类 -ger 动词", [
                ("diriger", "领导；管理；指向", "B1"),
                ("juger", "判断；审判；认为", "B1"),
                ("préjuger", "预断；抱有偏见", "C1"),
                ("exiger", "要求；苛求", "B2"),
                ("rédiger", "撰写；起草", "B2"),
                ("interroger", "询问；审问", "B1"),
                ("s'interroger", "自问；思考", "B2"),
            ]),
        ],
    },
    {
        "id": "CER",
        "name": "-cer 型（c 后接 a/o 变 ç：commençons）",
        "group": "g1",
        "difficulty": 2,
        "rule": "为保持软音 [s]，在 a 和 o 前 c 变为软音符 ç：nous commençons，je commençais。",
        "families": [
            ("commencer / avancer 家族", "进程与推进动词", [
                ("commencer", "开始", "A1"),
                ("recommencer", "重新开始", "A2"),
                ("avancer", "前进；推进", "A2"),
                ("devancer", "赶在前面；领先", "C1"),
            ]),
            ("placer 家族（词根 -plac- 位置）", "放置与替换家族", [
                ("placer", "放置；安顿", "B1"),
                ("déplacer", "移动；搬动", "B1"),
                ("remplacer", "代替；替换", "A2"),
                ("se déplacer", "出行；移动", "A2"),
            ]),
            ("lancer / annoncer 家族（发布与宣告）", "传播与行动动词", [
                ("lancer", "投掷；发起；推出", "B1"),
                ("relancer", "重新发起；再次推动", "B2"),
                ("annoncer", "宣布；预告", "A2"),
                ("prononcer", "发音；宣判；发表", "B1"),
                ("renoncer", "放弃；断念", "B2"),
                ("dénoncer", "揭发；谴责", "B2"),
            ]),
        ],
    },
    {
        "id": "YER",
        "name": "-oyer / -uyer / -ayer 型（y → i：nettoie / paie）",
        "group": "g1",
        "difficulty": 2,
        "rule": "在不发音词尾 -e/-es/-ent 及将来时/条件式前 y 变 i（nettoyer → je nettoie, je nettoierai）；-ayer 可保留 y 或变 i（je paie / je paye）。",
        "families": [
            ("payer / essayer 家族（-ayer 双形可接受）", "y 可变 i 亦可保留 y", [
                ("payer", "支付；付款", "A1"),
                ("essayer", "尝试；试穿", "A1"),
                ("balayer", "清扫；扫视", "B1"),
                ("effrayer", "使害怕；惊吓", "B2"),
            ]),
            ("employer / nettoyer / appuyer 家族（-oyer/-uyer 必变 i）", "单数与第三复数 y 必须变 i", [
                ("nettoyer", "清洁；打扫", "A2"),
                ("employer", "使用；雇用", "B1"),
                ("déployer", "展开；部署", "C1"),
                ("appuyer", "按压；支持", "B1"),
                ("ennuyer", "使厌烦；困扰", "B1"),
                ("s'ennuyer", "感到无聊", "A2"),
            ]),
        ],
    },
    {
        "id": "ENVOYER",
        "name": "envoyer 型（y → i 且将来时词干 enverr-）",
        "group": "g1",
        "difficulty": 3,
        "rule": "现在时遵循 -oyer 规则（j'envoie / nous envoyons），但简单将来时与条件式词干高度不规则：enverr-（j'enverrai）。",
        "families": [
            ("envoyer 家族", "寄送与派遣家族", [
                ("envoyer", "寄；发送；派遣", "A1"),
                ("renvoyer", "退回；解雇；推迟", "B1"),
            ]),
        ],
    },
    {
        "id": "APPELER_JETER",
        "name": "-eler / -eter 双写辅音型（appeler / jeter）",
        "group": "g1",
        "difficulty": 2,
        "rule": "在静音词尾前双写 l 或 t：j'appelle / nous appelons / j'appellerai；je jette / nous jetons / je jetterai。",
        "families": [
            ("appeler 家族", "呼唤与命名家族", [
                ("appeler", "叫；呼唤；打电话", "A1"),
                ("rappeler", "回电话；提醒；召回", "A2"),
                ("s'appeler", "名叫", "A1"),
                ("se rappeler", "记得；回想起", "B1", {"pp_agree": False}),
            ]),
            ("jeter 家族", "投掷与规划家族", [
                ("jeter", "扔；投掷", "A2"),
                ("rejeter", "拒绝；排斥；抛弃", "B2"),
                ("projeter", "计划；投射；放映", "B2"),
            ]),
        ],
    },
    {
        "id": "E_GRAVE",
        "name": "词干静音 e → è 型（acheter / lever / mener）",
        "group": "g1",
        "difficulty": 2,
        "rule": "倒数第二音节静音 e 在不发音词尾及将来时/条件式前变为开音 è：j'achète / nous achetons / j'achèterai。",
        "families": [
            ("acheter 家族", "-eter 不双写而变 è 的代表家族", [
                ("acheter", "购买", "A1"),
                ("racheter", "赎回；回购；弥补", "B2"),
            ]),
            ("lever 家族（词根 -lev- 举起/升起）", "核心词干 e→è 家族", [
                ("lever", "举起；抬起", "A2"),
                ("se lever", "起床；站起来", "A1"),
                ("élever", "抚养；提高；建造", "B1"),
                ("soulever", "抬起；激起；提出", "B2"),
                ("relever", "重新竖起；指出；应对", "B2"),
                ("enlever", "脱下；拿走；绑架", "A2"),
                ("achever", "完成；结束", "B2"),
            ]),
            ("mener 家族（词根 -men- 引导/带领）", "携带人物移动高频家族", [
                ("mener", "带领；通向；开展", "B1"),
                ("amener", "带来（某人）；引起", "A2"),
                ("emmener", "带走（某人）", "A2"),
                ("ramener", "带回（某人）", "B1"),
                ("promener", "遛；带…散步", "A2"),
                ("se promener", "散步", "A1"),
            ]),
            ("peser / geler 家族", "度量与自然变化家族", [
                ("peser", "称重；重达；权衡", "B1"),
                ("geler", "结冰；冻结", "B1"),
                ("congeler", "冷冻", "B2"),
            ]),
        ],
    },
    {
        "id": "E_ACUTE_GRAVE",
        "name": "词干闭音 é → è 型（préférer / céder / protéger）",
        "group": "g1",
        "difficulty": 2,
        "rule": "现在时与虚拟式单数及第三复数 é 变 è（je préfère / nous préférons）；但将来时与条件式保留原 é（je préférerai）！",
        "families": [
            ("préférer / espérer 家族", "愿望与偏好家族", [
                ("préférer", "更喜欢；宁愿", "A1"),
                ("espérer", "希望；期盼", "A2"),
                ("désespérer", "绝望；使绝望", "B2"),
                ("conférer", "授予；赋予；商议", "C1"),
            ]),
            ("répéter / inquiéter 家族", "表达与情绪家族", [
                ("répéter", "重复；排练", "A2"),
                ("compléter", "补充；完善", "B1"),
                ("interpréter", "解释；口译；演奏", "B2"),
                ("inquiéter", "使担忧", "B1"),
                ("s'inquiéter", "担心；焦虑", "A2"),
            ]),
            ("céder 家族（词根 -céd- 让步/行进）", "学术与书面高频家族", [
                ("céder", "让步；转让；屈服", "B2"),
                ("posséder", "拥有；具备", "B1"),
                ("accéder", "进入；达到；访问", "B2"),
                ("succéder", "继承；接替；紧随", "B2"),
                ("précéder", "先于；在…之前", "B2"),
                ("concéder", "承认；让与", "C1"),
            ]),
            ("gérer / protéger 家族", "管理与保护（protéger 同时含 g→ge 变化）", [
                ("gérer", "管理；经营", "B1"),
                ("suggérer", "建议；暗示", "B2"),
                ("exagérer", "夸张；夸大", "B1"),
                ("protéger", "保护", "A2"),
                ("abréger", "缩短；节略", "C1"),
            ]),
        ],
    },

    # ==================== 第二组 -ir (-issons) ====================
    {
        "id": "IR2",
        "name": "第二组 -ir（标准 -issons 型：finir）",
        "group": "g2",
        "difficulty": 1,
        "rule": "复数与未完成过去时、现在分词均插入扩展词缀 -iss-：je finis, nous finissons, je finissais, finissant；过去分词 -i。",
        "families": [
            ("finir / choisir / réussir 家族（基础第二组）", "A1-A2 核心第二组动词", [
                ("finir", "结束；完成", "A1"),
                ("définir", "定义；界定", "B1"),
                ("choisir", "选择", "A1"),
                ("réussir", "成功；考取", "A2"),
                ("grandir", "长大；增高", "A2"),
                ("remplir", "填满；填写；履行", "A2"),
                ("accomplir", "完成；实现（使命）", "B2"),
            ]),
            ("agir 家族（行动与互动）", "词根 ag- 家族", [
                ("agir", "行动；起作用", "B1"),
                ("réagir", "反应；回应", "B1"),
                ("interagir", "互动；相互作用", "B2"),
            ]),
            ("établir / bâtir / investir 家族（建设与制度）", "社会与书面高频第二组动词", [
                ("établir", "建立；确立；制定", "B1"),
                ("rétablir", "恢复；重建", "B2"),
                ("bâtir", "建造；创立", "B2"),
                ("investir", "投资；投入", "B2"),
                ("garantir", "保证；担保", "B1"),
                ("saisir", "抓住；理解；扣押", "B2"),
            ]),
            ("réfléchir / obéir / avertir 家族（认知与规范）", "思维与人际第二组动词", [
                ("réfléchir", "思考；反射", "A2"),
                ("obéir", "服从；遵守", "B1"),
                ("avertir", "警告；通知", "B2"),
                ("guérir", "治愈；康复", "B1"),
                ("nourrir", "喂养；滋养", "B1"),
                ("enrichir", "使富裕；丰富", "B2"),
                ("affaiblir", "削弱；使衰弱", "C1"),
            ]),
        ],
    },
    {
        "id": "HAIR",
        "name": "haïr 型（单数去分音符 ï→i，嘘音 h）",
        "group": "g2",
        "difficulty": 3,
        "rule": "嘘音 h 不省音（je hais，不写 j'）；现在时与命令式单数去掉分音符（je hais, tu hais, il hait），其余全保留 ï（nous haïssons, haï）。",
        "families": [
            ("haïr 家族", "特殊第二组动词", [
                ("haïr", "憎恨；痛恨", "B2"),
            ]),
        ],
    },

    # ==================== 第三组：核心高频多词干动词 ====================
    {
        "id": "ALLER",
        "name": "aller 型（四词干交替：vais / all- / ir- / aill-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "唯一不规则 -er 动词：现在时 vais/vas/va/allons/allez/vont；将来时 ir-；虚拟式 aille/allions；助动词用 être。",
        "families": [
            ("aller 家族", "移动与最近将来时助动词", [
                ("aller", "去；前往；（身体）好", "A1", "être"),
            ]),
        ],
    },
    {
        "id": "FAIRE",
        "name": "faire 型（fais / faites / font · fer- · fass-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "现在时 vous faites, ils font；将来时词干 fer-；虚拟式词干 fass-；过去分词 fait。",
        "families": [
            ("faire 家族", "行为与制造核心派生家族", [
                ("faire", "做；制造；从事", "A1"),
                ("refaire", "重做；翻新", "A2"),
                ("défaire", "解开；拆散；击败", "B2"),
                ("satisfaire", "使满意；满足", "B2"),
                ("contrefaire", "伪造；模仿", "C1"),
            ]),
        ],
    },
    {
        "id": "VENIR_TENIR",
        "name": "venir / tenir 型（vien- / ven- / viendr- / vin-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "三词干鼻化交替：单数 -iens/-ient，一二复数 -enons/-enez，三复数 -iennent；将来时 -iendr-；简单过去时 vin-/tin-；过去分词 -enu。",
        "families": [
            ("venir 家族（多用 être 助动词）", "词根 -ven- 到来与演变家族", [
                ("venir", "来；来自", "A1", "être"),
                ("devenir", "变成；成为", "A2", "être"),
                ("revenir", "回来；重现", "A2", "être"),
                ("parvenir", "到达；设法做到", "B2", "être"),
                ("intervenir", "介入；干预；发言", "B2", "être"),
                ("survenir", "突然发生；降临", "C1", "être"),
                ("se souvenir", "记得；回忆起", "A2"),
                ("prévenir", "预先通知；预防（avoir）", "B1", "avoir"),
                ("convenir", "合适；商定", "B2", "avoir"),
            ]),
            ("tenir 家族（使用 avoir 助动词）", "词根 -ten- 握持与维系家族", [
                ("tenir", "拿着；保持；坚持", "A2"),
                ("obtenir", "获得；取得", "B1"),
                ("retenir", "留住；记住；克制", "B1"),
                ("maintenir", "维持；保持", "B1"),
                ("soutenir", "支持；支撑；答辩", "B1"),
                ("contenir", "包含；容纳；抑制", "B1"),
                ("appartenir", "属于", "B1"),
                ("entretenir", "保养；维持；供养", "B2"),
                ("s'abstenir", "弃权；戒绝；克制", "C1"),
            ]),
        ],
    },
    {
        "id": "PRENDRE",
        "name": "prendre 型（prends / prenons / prennent · pris）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数保留 d（prends/prend），复数去 d（prenons/prennent），虚拟式 prenn-/pren-；过去分词 pris，简单过去时 pris。",
        "families": [
            ("prendre 家族", "词根 -prend- 获取与认知家族", [
                ("prendre", "拿；乘坐；吃喝", "A1"),
                ("apprendre", "学习；得知", "A1"),
                ("comprendre", "理解；包含", "A1"),
                ("reprendre", "重新开始；收回；指正", "B1"),
                ("surprendre", "使惊讶；撞见", "B1"),
                ("entreprendre", "着手进行；承办", "B2"),
            ]),
        ],
    },
    {
        "id": "METTRE",
        "name": "mettre 型（mets / mettons · mis）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数单写 t（je mets, il met），复数双写 tt（nous mettons）；过去分词 mis，简单过去时 mis。",
        "families": [
            ("mettre 家族", "词根 -mett- 置放与传递家族", [
                ("mettre", "放；穿戴；花费", "A1"),
                ("se mettre", "开始（à）；坐下；穿衣", "A2"),
                ("permettre", "允许；使能够", "A2"),
                ("promettre", "承诺；预示", "A2"),
                ("remettre", "放回；推迟；转交", "B1"),
                ("admettre", "承认；接纳；容许", "B2"),
                ("soumettre", "使服从；提交", "B2"),
                ("transmettre", "传递；传播；遗传", "B2"),
                ("commettre", "犯（错误/罪行）", "B2"),
                ("omettre", "遗漏；疏忽", "C1"),
                ("compromettre", "危及；损害；连累", "C1"),
            ]),
        ],
    },

    # ==================== 第三组：-oir 情态与视觉认知系列 ====================
    {
        "id": "POUVOIR",
        "name": "pouvoir 型（peux/puis · pouvons · pourr- · puiss-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "第一单数可作 peux 或书面语 puis；将来时双写 r（pourrai）；虚拟式单一词干 puiss-；无命令式；过去分词 pu。",
        "families": [
            ("pouvoir 家族", "能力与许可情态核心词", [
                ("pouvoir", "能够；可以", "A1"),
            ]),
        ],
    },
    {
        "id": "VOULOIR",
        "name": "vouloir 型（veux/voulons/veulent · voudr- · veuill-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "将来时词干 voudr-；虚拟式 veuille/voulions；命令式常用礼貌形式 veuillez；过去分词 voulu。",
        "families": [
            ("vouloir 家族", "意愿情态核心词", [
                ("vouloir", "想要；愿意", "A1"),
            ]),
        ],
    },
    {
        "id": "DEVOIR",
        "name": "devoir 型（dois/devons/doivent · devr- · dû）",
        "group": "g3",
        "difficulty": 3,
        "rule": "将来时词干 devr-；阳性单数过去分词带长音符 dû（阴性 due、复数 dus 去长音符！）。",
        "families": [
            ("devoir 家族", "义务与推测情态核心词", [
                ("devoir", "必须；应该；欠", "A1"),
            ]),
        ],
    },
    {
        "id": "SAVOIR",
        "name": "savoir 型（sais/savons · saur- · sach- · su）",
        "group": "g3",
        "difficulty": 3,
        "rule": "将来时词干 saur-；虚拟式 sach-；命令式与现在分词同用 sach-（sache, sachons, sachez / sachant）；过去分词 su。",
        "families": [
            ("savoir 家族", "知识与技能核心词", [
                ("savoir", "知道；会；懂得", "A1"),
            ]),
        ],
    },
    {
        "id": "RECEVOIR",
        "name": "recevoir 型（-cevoir：reçois / recevons / reçu）",
        "group": "g3",
        "difficulty": 3,
        "rule": "所有 -cevoir 动词完全同型：o/u 前 c 变 ç（je reçois, reçu）；将来时 recevr-。",
        "families": [
            ("recevoir 家族（-cevoir 家族）", "感知与接收核心家族", [
                ("recevoir", "收到；接待", "A2"),
                ("apercevoir", "瞥见；察觉", "B1"),
                ("s'apercevoir", "意识到；发觉", "B1", {"pp_agree": True}),
                ("concevoir", "构思；理解；孕育", "B2"),
                ("décevoir", "使失望", "B1"),
                ("percevoir", "感知；领取（薪酬）", "B2"),
            ]),
        ],
    },
    {
        "id": "VOIR",
        "name": "voir / prévoir / pourvoir 型（vois / voyons / vu）",
        "group": "g3",
        "difficulty": 3,
        "rule": "voir/revoir 将来时为 verr-；注意派生词差异：prévoir 将来时为 prévoirai，pourvoir 将来时为 pourvoirai 且简单过去时为 pourvus！",
        "families": [
            ("voir 家族", "视觉与预见家族（注意将来时分化）", [
                ("voir", "看见；看望", "A1"),
                ("revoir", "再见；复习", "A2"),
                ("entrevoir", "隐约看见；预感", "C1"),
                ("prévoir", "预见；预计；安排", "B1"),
                ("pourvoir", "供给；配备；填补", "C1"),
            ]),
        ],
    },
    {
        "id": "MOUVOIR",
        "name": "mouvoir / émouvoir / promouvoir 型",
        "group": "g3",
        "difficulty": 3,
        "rule": "现在时 meus/mouvons/meuvent，将来时 mouvr-；mouvoir 阳性单数过去分词 mû，而 émouvoir → ému、promouvoir → promu 无长音符。",
        "families": [
            ("mouvoir 家族（推动与感动）", "词根 -mouv- 高阶家族", [
                ("émouvoir", "使感动；触动", "B2"),
                ("promouvoir", "晋升；推广；促进", "B2"),
                ("mouvoir", "推动；驱使", "C1"),
            ]),
        ],
    },
    {
        "id": "ASSEOIR",
        "name": "asseoir 型（assieds / assois 双套变位并存）",
        "group": "g3",
        "difficulty": 3,
        "rule": "现代法语两套标准变位均正确：① j'assieds / nous asseyons / j'assiérai；② j'assois / nous assoyons / j'assoirai；过去分词 assis。",
        "families": [
            ("asseoir 家族", "就座核心动词（双变体支持）", [
                ("s'asseoir", "坐下", "A2"),
                ("asseoir", "使坐下；确立（权威）", "B2"),
            ]),
        ],
    },
    {
        "id": "VALOIR",
        "name": "valoir / prévaloir 型（vaux / valons · vaudr- · vaill-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数 vaux/vaux/vaut，将来时 vaudr-；valoir 虚拟式为 vaille，而 prévaloir 虚拟式规则化为 prévale！",
        "families": [
            ("valoir 家族", "价值与优势家族", [
                ("valoir", "值；值得；赢得", "B1"),
                ("équivaloir", "相当于；等值于", "C1"),
                ("prévaloir", "占优势；胜过", "C1"),
            ]),
        ],
    },
    {
        "id": "IMPERSONNEL",
        "name": "falloir / pleuvoir 型（无人称动词 il）",
        "group": "g3",
        "difficulty": 3,
        "rule": "仅用于第三人称单数 il（pleuvoir 喻义可用第三复数）：il faut / il faudra / qu'il faille / il a fallu；il pleut / il pleuvra / il a plu。",
        "families": [
            ("falloir / pleuvoir 无人称家族", "天气与客观必要核心无人称动词", [
                ("falloir", "需要；必须（仅 il）", "A1", {"impersonal": "sg"}),
                ("pleuvoir", "下雨（仅 il / 喻义 ils）", "A1", {"impersonal": "3"}),
            ]),
        ],
    },

    # ==================== 第三组：不规则 -ir 系列 ====================
    {
        "id": "PARTIR_DORMIR",
        "name": "partir / dormir / sentir / servir 型（单数去末辅音）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数去掉词根末尾辅音 t/m/v（je pars, je dors, je sers），复数恢复（nous partons, nous dormons, nous servons）；过去分词 -i。",
        "families": [
            ("partir / sortir 家族（être 移动）", "出行与离开家族", [
                ("partir", "出发；离开", "A1", "être"),
                ("repartir", "再次出发；重新开始", "B1", "être"),
                ("sortir", "出去；外出；出版", "A1", "être"),
                ("ressortir", "再次出去；凸显", "B2", "être"),
            ]),
            ("dormir 家族", "睡眠家族", [
                ("dormir", "睡觉", "A1"),
                ("endormir", "哄睡；使麻痹", "B2"),
                ("s'endormir", "入睡；睡着", "A2"),
            ]),
            ("sentir / mentir 家族", "感知与言语家族", [
                ("sentir", "感觉；闻起来", "A2"),
                ("ressentir", "深切感受到；体会", "B1"),
                ("consentir", "同意；赞成", "B2"),
                ("mentir", "说谎", "B1"),
                ("démentir", "辟谣；否认", "C1"),
            ]),
            ("servir 家族", "服务与使用家族", [
                ("servir", "服务；端上；有用", "A2"),
                ("se servir", "使用（de）；自取食物", "A2"),
                ("desservir", "通达（交通）；损害", "C1"),
            ]),
        ],
    },
    {
        "id": "OUVRIR_CUEILLIR",
        "name": "ouvrir / cueillir 型（现在时按 -er 词尾变位的 -ir）",
        "group": "g3",
        "difficulty": 3,
        "rule": "不定式为 -ir，但现在时与命令式采用第一组词尾 -e, -es, -e（j'ouvre, tu ouvres, ouvre !）。ouvrir 过去分词 ouvert；cueillir 将来时 cueillerai！",
        "families": [
            ("ouvrir / couvrir / offrir 家族（过去分词 -ert）", "开启与赠予家族", [
                ("ouvrir", "打开；开启", "A1"),
                ("couvrir", "覆盖；遮盖；报道", "B1"),
                ("découvrir", "发现；揭开", "A2"),
                ("offrir", "赠送；提供", "A2"),
                ("souffrir", "受苦；患病；忍受", "B1"),
            ]),
            ("cueillir / assaillir 家族（过去分词 -i）", "采摘与接待家族（cueillir 将来时 -erai）", [
                ("accueillir", "欢迎；接待；容纳", "B1"),
                ("cueillir", "采摘", "B1"),
                ("recueillir", "收集；收留；听取", "B2"),
                ("assaillir", "袭击；困扰（将来时 -irai）", "C1"),
                ("tressaillir", "颤抖；战栗", "C1"),
            ]),
        ],
    },
    {
        "id": "ACQUERIR",
        "name": "acquérir 型（acquiers / acquérons / acquerr- / acquis）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数与三复数 é→ie（j'acquiers, ils acquièrent），将来时双写 r（j'acquerrai），过去分词 acquis。",
        "families": [
            ("acquérir 家族", "获取与征服高阶家族", [
                ("acquérir", "获得；习得；购置", "B2"),
                ("conquérir", "征服；赢得", "B2"),
                ("requérir", "需要；请求；传唤", "C1"),
            ]),
        ],
    },
    {
        "id": "COURIR",
        "name": "courir 型（cours / courons · courr- · couru）",
        "group": "g3",
        "difficulty": 3,
        "rule": "现在时 cour-，将来时与条件式双写 rr（je courrai），过去分词 couru，简单过去时 courus。",
        "families": [
            ("courir 家族", "奔跑与求助派生家族", [
                ("courir", "跑；奔跑", "A2"),
                ("parcourir", "走遍；浏览", "B1"),
                ("recourir", "求助于；诉诸", "B2"),
                ("secourir", "救援；救助", "B2"),
                ("concourir", "竞争；促成", "C1"),
            ]),
        ],
    },
    {
        "id": "MOURIR",
        "name": "mourir 型（meurs / mourons · mourr- · mort）",
        "group": "g3",
        "difficulty": 3,
        "rule": "词干元音交替 mour-/meur-（je meurs / nous mourons），将来时双写 rr（mourrai），过去分词 mort（助动词 être）。",
        "families": [
            ("mourir 家族", "生死核心动词", [
                ("mourir", "死；逝世", "A2", "être"),
            ]),
        ],
    },
    {
        "id": "FUIR_BOUILLIR",
        "name": "fuir / bouillir 型（fuis / fuyons · bous / bouillons）",
        "group": "g3",
        "difficulty": 3,
        "rule": "fuir 在元音前 i→y（nous fuyons, que je fuie）；bouillir 单数去掉 -ill（je bous, l'eau bout / nous bouillons）。",
        "families": [
            ("fuir 家族", "逃避家族", [
                ("fuir", "逃跑；逃避；漏水", "B1"),
                ("s'enfuir", "逃走；溜走", "B2"),
            ]),
            ("bouillir 家族", "沸腾动词", [
                ("bouillir", "沸腾；煮沸", "B2"),
            ]),
        ],
    },

    # ==================== 第三组：-re 言语与读写系列 ====================
    {
        "id": "DIRE",
        "name": "dire / interdire 型（vous dites vs vous interdisez）",
        "group": "g3",
        "difficulty": 3,
        "rule": "dire/redire 第二复数为 vous dites/redites；但 interdire/prédire/contredire/médire 第二复数为规则 -isez（vous interdisez）！maudire 复数按第二组 -issons！",
        "families": [
            ("dire 家族", "言语与禁令派生家族（注意 vous 词形分化）", [
                ("dire", "说；告诉", "A1"),
                ("redire", "重说；挑剔", "B1"),
                ("interdire", "禁止", "B1"),
                ("prédire", "预言；预测", "B2"),
                ("contredire", "反驳；与…矛盾", "B2"),
                ("médire", "说坏话；诽谤", "C1"),
                ("maudire", "诅咒（nous maudissons）", "C1"),
            ]),
        ],
    },
    {
        "id": "LIRE",
        "name": "lire 型（lis / lisons · lu）",
        "group": "g3",
        "difficulty": 3,
        "rule": "词干元音间添 s 读 [z]（nous lisons, je lisais）；过去分词 lu，简单过去时 lus。",
        "families": [
            ("lire 家族", "阅读与选举家族", [
                ("lire", "阅读；读", "A1"),
                ("relire", "重读；校阅", "A2"),
                ("élire", "选举；推选", "B1"),
            ]),
        ],
    },
    {
        "id": "ECRIRE",
        "name": "écrire 型（écris / écrivons · écrit）",
        "group": "g3",
        "difficulty": 3,
        "rule": "复数与未完成过去时、虚拟式词干添 v（nous écrivons, j'écrivais）；过去分词 écrit。",
        "families": [
            ("écrire 家族（词根 -scri- 书写）", "书写与规范派生家族", [
                ("écrire", "写；写作", "A1"),
                ("décrire", "描述；描写", "A2"),
                ("inscrire", "登记；刻写", "B1"),
                ("s'inscrire", "报名；注册", "A2"),
                ("prescrire", "开处方；规定", "B2"),
                ("souscrire", "认购；赞同；订阅", "C1"),
                ("transcrire", "转录；誊写", "C1"),
                ("proscrire", "禁止；废除", "C1"),
            ]),
        ],
    },
    {
        "id": "RIRE_SUFFIRE",
        "name": "rire / suffire 型（ris/rions/ri · suffis/suffisons/suffi）",
        "group": "g3",
        "difficulty": 3,
        "rule": "rire 未完成过去时与虚拟式出现双 ii（nous riions, vous riiez）；suffire 过去分词 suffi 无阴复数变化（confire → confit）。",
        "families": [
            ("rire 家族", "欢笑家族（双 ii 经典考点）", [
                ("rire", "笑", "A2"),
                ("sourire", "微笑", "A2"),
            ]),
            ("suffire / confire 家族", "充足与腌制家族", [
                ("suffire", "足够；足以", "B1"),
                ("confire", "蜜饯；油封慢炖", "C1"),
            ]),
        ],
    },

    # ==================== 第三组：-aître / -oître / -aire / -oire ====================
    {
        "id": "CONNAITRE_NAITRE",
        "name": "connaître / naître / croître 型（t 前保留 î）",
        "group": "g3",
        "difficulty": 3,
        "rule": "凡词尾以 t 开头处保留长音符 î（il connaît, il naîtra）；connaître → connu；naître → né / je naquis（être）；croître → crû。",
        "families": [
            ("connaître / paraître 家族", "认知与显现家族", [
                ("connaître", "认识；了解", "A1"),
                ("reconnaître", "认出；承认", "B1"),
                ("méconnaître", "不了解；低估；无视", "C1"),
                ("paraître", "显得；出版", "B1"),
                ("apparaître", "出现；显现", "B1"),
                ("disparaître", "消失", "B1"),
            ]),
            ("naître 家族（être 助动词）", "诞生与复兴家族", [
                ("naître", "出生；诞生", "A2", "être"),
                ("renaître", "重生；复兴（无过去分词）", "C1", "être"),
            ]),
            ("croître 家族", "增长家族（注意与 croire 区分）", [
                ("croître", "生长；增长（je croîs / crû）", "C1"),
                ("accroître", "增加；扩大（accru）", "B2"),
            ]),
        ],
    },
    {
        "id": "PLAIRE_TAIRE",
        "name": "plaire / taire 型（il plaît vs il tait · plu / tu）",
        "group": "g3",
        "difficulty": 3,
        "rule": "plaire/déplaire 第三单数带 î（il plaît），过去分词 plu（se plaire 永不配合！）；taire 第三单数无长音符（il tait），过去分词 tu。",
        "families": [
            ("plaire / se taire 家族", "喜好与沉默高频家族", [
                ("plaire", "讨人喜欢；使愉快", "A2"),
                ("déplaire", "使不快；惹人讨厌", "B2"),
                ("se plaire", "喜欢待在；相处融洽", "B2", {"pp_agree": False}),
                ("se taire", "保持沉默；闭嘴", "B1"),
                ("taire", "隐瞒；绝口不提", "C1"),
            ]),
        ],
    },
    {
        "id": "BOIRE_CROIRE",
        "name": "boire / croire 型（bois/buvons/boivent · crois/croyons）",
        "group": "g3",
        "difficulty": 3,
        "rule": "boire 三词干（bois / buvons / boivent），过去分词 bu；croire 元音前 i→y（nous croyons），过去分词 cru。",
        "families": [
            ("boire 家族", "饮用核心动词", [
                ("boire", "喝；饮用", "A1"),
            ]),
            ("croire 家族", "信念与信任核心动词", [
                ("croire", "相信；认为", "A2"),
            ]),
        ],
    },
    {
        "id": "TRAIRE",
        "name": "extraire / distraire 型（无简单过去时）",
        "group": "g3",
        "difficulty": 3,
        "rule": "现在时 j'extrais / nous extrayons / ils extraient；过去分词 extrait；缺省简单过去时与虚拟式未完成过去时。",
        "families": [
            ("traire 派生家族", "提取与消遣家族", [
                ("distraire", "使分心；使娱乐", "B2"),
                ("extraire", "提取；开采；摘录", "B2"),
                ("soustraire", "减去；使免受", "C1"),
            ]),
        ],
    },

    # ==================== 第三组：-vre / -uire / -clure ====================
    {
        "id": "VIVRE_SUIVRE",
        "name": "vivre / suivre 型（vis/vivons/vécu · suis/suivons/suivi）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数去掉词根 v（je vis, je suis — 注意与 être 同形！），复数恢复 v；vivre 过去分词 vécu，suivre 过去分词 suivi。",
        "families": [
            ("vivre 家族", "生命与幸存家族", [
                ("vivre", "生活；活着；经历", "A2"),
                ("survivre", "幸存；比…长命", "B1"),
            ]),
            ("suivre 家族", "跟随与修读家族", [
                ("suivre", "跟随；修读（课程）；遵守", "A2"),
                ("poursuivre", "追赶；继续；起诉", "B2"),
            ]),
        ],
    },
    {
        "id": "CONDUIRE",
        "name": "conduire / nuire 型（-uire → -uisons · -uit / nui）",
        "group": "g3",
        "difficulty": 3,
        "rule": "所有 -uire 动词复数均加 s（conduisons, traduisons），简单过去时 -uisis；绝大多数过去分词为 -uit，唯 nuire/luire 为无 t 的 nui/lui！",
        "families": [
            ("conduire / produire / traduire 家族（-duire）", "高频生产与转化家族", [
                ("conduire", "驾驶；引导；通向", "A2"),
                ("produire", "生产；产生；制作", "B1"),
                ("traduire", "翻译；体现", "A2"),
                ("réduire", "减少；降低；缩减", "B1"),
                ("introduire", "引入；介绍；插入", "B2"),
                ("séduire", "吸引；迷住；诱惑", "B2"),
                ("induire", "诱导；推论", "C1"),
            ]),
            ("construire / détruire / instruire 家族（-struire）", "建造与教育家族", [
                ("construire", "建造；构建", "B1"),
                ("détruire", "摧毁；破坏", "B1"),
                ("instruire", "教导；审理（案件）", "C1"),
                ("cuire", "烹饪；烤；煮熟", "A2"),
            ]),
            ("nuire / luire 家族（过去分词无 -t）", "特殊过去分词 nui / lui", [
                ("nuire", "损害；危害（过去分词 nui）", "B2"),
                ("luire", "发光；闪烁（过去分词 lui）", "C1"),
            ]),
        ],
    },
    {
        "id": "CONCLURE_CLORE",
        "name": "conclure / inclure / clore 型",
        "group": "g3",
        "difficulty": 3,
        "rule": "conclure/exclure 过去分词无 s（conclu, exclu），而 inclure 过去分词带 s（inclus / incluse）！clore 缺省部分时态，过去分词 clos。",
        "families": [
            ("conclure / inclure 家族", "结论与包含家族（经典过去分词对比）", [
                ("conclure", "得出结论；缔结", "B2"),
                ("exclure", "排除；开除", "B2"),
                ("inclure", "包含；纳入（p.p. inclus）", "B2"),
                ("clore", "关闭；结束（正式语体）", "C1"),
            ]),
        ],
    },

    # ==================== 第三组：-dre / -pre / -tre / -cre / -oudre ====================
    {
        "id": "RENDRE_BATTRE_ROMPRE",
        "name": "-dre / -battre / -rompre 型（规律型第三组）",
        "group": "g3",
        "difficulty": 2,
        "rule": "标准 -dre 第三单数不加 t（il attend, il vend），过去分词 -du；battre 单数单 t（il bat / battu）；rompre 第三单数加 t（il rompt / rompu）。",
        "families": [
            ("attendre / tendre 家族（词根 -tend-）", "延伸与期待家族", [
                ("attendre", "等待；期待", "A1"),
                ("entendre", "听见；理解；打算", "A1"),
                ("s'entendre", "相处融洽；达成一致", "B1"),
                ("tendre", "伸出；绷紧；趋向", "B2"),
                ("étendre", "展开；扩大；晾晒", "B2"),
                ("prétendre", "声称；自诩", "B2"),
                ("détendre", "使放松；缓和", "B1"),
                ("se détendre", "放松休息", "A2"),
            ]),
            ("rendre / vendre / perdre / répondre 家族", "核心日常 -dre 动词", [
                ("rendre", "归还；使变得", "A2"),
                ("se rendre", "前往；投降；意识到", "B1"),
                ("vendre", "出售；卖", "A1"),
                ("défendre", "保卫；禁止；辩护", "B1"),
                ("descendre", "下来；下车；入住", "A1", "être"),
                ("perdre", "丢失；输掉；浪费", "A2"),
                ("répondre", "回答；回应；符合", "A1"),
                ("confondre", "混淆；使困惑", "B2"),
                ("dépendre", "取决于；依赖", "B1"),
                ("suspendre", "悬挂；暂停；中止", "B2"),
            ]),
            ("battre 家族", "搏击与讨论家族", [
                ("battre", "打；击败；（心）跳动", "B1"),
                ("se battre", "战斗；打架；奋斗", "B1"),
                ("combattre", "与…作战；抗击", "B2"),
                ("débattre", "辩论；讨论", "B2"),
                ("abattre", "砍倒；击落；使沮丧", "B2"),
            ]),
            ("rompre 家族（il rompt）", "断裂与中断家族", [
                ("interrompre", "打断；中断", "B1"),
                ("rompre", "折断；断绝；破裂", "B2"),
                ("corrompre", "贿赂；腐蚀；损坏", "C1"),
            ]),
        ],
    },
    {
        "id": "INDRE",
        "name": "-indre 型（peindre / craindre / joindre → -gn-）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数去 d 变 -s/-s/-t（je peins, il peint），复数 nd 变为颚化鼻音 gn（nous peignons, nous craignons, nous joignons）；过去分词 -int。",
        "families": [
            ("peindre / atteindre 家族（-eindre）", "高频 -eindre 家族", [
                ("éteindre", "熄灭；关掉（电器）", "A2"),
                ("peindre", "绘画；油漆", "B1"),
                ("atteindre", "到达；达到；实现", "B1"),
                ("feindre", "假装；佯装", "C1"),
                ("restreindre", "限制；缩减", "C1"),
            ]),
            ("craindre / plaindre 家族（-aindre）", "畏惧与同情家族", [
                ("craindre", "害怕；担心；畏惧", "B1"),
                ("plaindre", "同情；怜悯", "B1"),
                ("se plaindre", "抱怨；投诉", "B1"),
                ("contraindre", "强迫；迫使", "C1"),
            ]),
            ("joindre 家族（-oindre）", "连接与汇合家族", [
                ("rejoindre", "会合；加入；回到", "B1"),
                ("joindre", "连接；附上；联系上", "B1"),
                ("adjoindre", "增派；附加", "C1"),
            ]),
        ],
    },
    {
        "id": "VAINCRE",
        "name": "vaincre 型（il vainc · nous vainquons · vaincu）",
        "group": "g3",
        "difficulty": 3,
        "rule": "第三单数不加 t 保留 c（il vainc）；元音前（不含 u）c 变为 qu（nous vainquons, je vainquais, que je vainque）；过去分词 vaincu。",
        "families": [
            ("vaincre 家族", "说服与战胜高阶家族", [
                ("convaincre", "说服；使信服", "B1"),
                ("vaincre", "战胜；克服", "B2"),
            ]),
        ],
    },
    {
        "id": "RESOUDRE_COUDRE",
        "name": "résoudre / absoudre / coudre 型（-oudre 三大分支）",
        "group": "g3",
        "difficulty": 3,
        "rule": "résoudre 复数 -solv-，过去分词 résolu；dissoudre/absoudre 过去分词为 dissous(dissoute)/absous(absoute) 且无简单过去时；coudre 复数 cousons，过去分词 cousu。",
        "families": [
            ("résoudre / dissoudre 家族", "解决与消解高阶家族", [
                ("résoudre", "解决；决心（p.p. résolu）", "B2"),
                ("dissoudre", "溶解；解散（p.p. dissous/dissoute）", "C1"),
                ("absoudre", "赦免；免罪（p.p. absous/absoute）", "C1"),
            ]),
            ("coudre / moudre 家族", "缝纫与研磨传统变位", [
                ("coudre", "缝纫；缝合（nous cousons / cousu）", "B2"),
                ("moudre", "研磨；磨碎（nous moulons / moulu）", "C1"),
            ]),
        ],
    },
]
