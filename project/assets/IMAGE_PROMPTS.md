# 圖像生成提示紀錄

生成方式：Codex 內建 ImageGen。兩張使用者提供的現代二次元人物圖只作為畫風參考，不作為人物身分、服裝或構圖來源。

## 六位人物共用提示

```text
Use case: stylized-concept
Asset type: game character portrait for a Gradio literary exploration interface
Style/medium: polished semi-realistic 2D anime illustration with believable human facial anatomy, natural skin lighting, delicate expressive eyes and fine line art; blend in subtle Chinese ink-wash edges, watercolor blooms and xuan-paper texture; more realistic than chibi.
Scene/backdrop: original Grand View Garden-inspired classical garden or interior, softly rendered in ink wash.
Composition/framing: vertical upper-body portrait, three-quarter view, face and costume unobstructed, natural hands, generous margin.
Constraints: one character only; original classical Chinese aristocratic costume; no real-actor resemblance; no text, calligraphy, logo or watermark; non-sexualized; do not copy television adaptations.
```

人物差異：

- 林黛玉：青瓷綠、霧藍與象牙白，竹蘭紋，敏銳而略帶憂思。
- 薛寶釵：暖象牙、柔金與藕粉，牡丹紋，沉靜周全，手持書冊。
- 賈寶玉：朱紅、象牙白與墨黑，紅玉墜，溫柔而帶反叛氣質，明確男性造型。
- 賈探春：深紫、桑葚色與青綠，鳶尾與幾何紋，端正果決，身旁有家務卷冊。
- 王熙鳳：朱紅、酒紅與古金，鳳凰雲紋，成熟有權威感，身旁有帳冊。
- 史湘雲：天青、杏色與象牙白，雲與野花紋，爽朗有生命力，手持詩卷。

## 首頁六人合照提示

```text
Use case: stylized-concept
Asset type: wide homepage hero for a literary personality exploration game
Create exactly six distinct Dream of the Red Chamber characters in Grand View Garden: five women and one clearly male Jia Baoyu. Preserve the portrait anchors' faces, hair, personality and palettes. Place Jia Baoyu in muted crimson near the center; Lin Daiyu in celadon near bamboo; Xue Baochai in ivory and dusty rose; Jia Tanchun in mulberry and teal; Wang Xifeng in vermilion and antique gold; Shi Xiangyun in sky blue and apricot. Wide cinematic 16:9 composition, luminous spring morning, peach blossom, water, pavilion and pale ink mist. Polished semi-realistic 2D anime blended with Chinese ink wash and watercolor on xuan paper. Exactly six unique characters, all faces visible; no duplicate or merged faces; no extra people; no text, logo or watermark; no real-actor or television-adaptation likeness.
```

## 七關共用場景背景

生成方式：Codex 內建 ImageGen；以 `cover_group.png` 作為畫風參考。七張皆採 16:9、半寫實二次元、水墨與宣紙水彩質感，並明確要求無人物、無人影、無文字、無標誌，方便與任一主要互動人物立繪組合。

- `scene_1_banquet.png`：家族宴席散場後的華美廳堂，以空座與未動的茶暗示遭到冷落。
- `scene_2_poetry.png`：晨光中的大觀園詩亭，桌上有空白詩箋、筆墨與盛開海棠。
- `scene_3_rumor.png`：雨後月夜長廊、半掩紙門、飄動紗簾與無字信封，呈現流言的不安。
- `scene_4_alliance.png`：雨暮私密茶室，對坐的兩杯茶、摺扇與封蠟信件象徵拉攏與交換。
- `scene_5_medicine.png`：藥材庫房、藥櫃、秤與空白帳冊，呈現規矩、短缺與友人需求的衝突。
- `scene_6_marriage.png`：對稱而沉重的長輩正廳、紅金禮盒與燭火，暗示被安排的人生婚事。
- `scene_7_decline.png`：深秋薄暮的衰敗園林、落葉、乾池與棄置箱籠，表現繁華消散與新去路。

共用核心提示：

```text
Wide cinematic 16:9 environment background matching the supplied artwork's polished semi-realistic 2D anime aesthetic, delicate Chinese ink-wash and watercolor texture on xuan paper, refined classical Chinese architecture. Environment only: absolutely no people, figures, silhouettes, faces, or human-shaped shadows. No readable writing, calligraphy, text, logo, border, or watermark. Detailed and graceful, with clear space for game UI; not photorealistic and not chibi.
```

