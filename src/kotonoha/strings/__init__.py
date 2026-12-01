"""UI internationalization (menus, settings).

A lightweight string table keyed by a stable id, with simplified Chinese,
traditional Chinese, Japanese and English. A :class:`Translator` owns the
active language for one composed UI graph; it is deliberately not process-global.
"""

from __future__ import annotations

from ..i18n import normalize_to_apple_tag, system_translation_language
from .cache import CACHE_STRINGS
from .search import SEARCH_STRINGS
from .translation import TRANSLATION_STRINGS

# (value, display label) for the settings picker.
UI_LANGUAGES: tuple[tuple[str, str], ...] = (
    ("auto", "跟随系统 / Auto"),
    ("zh-Hans", "简体中文"),
    ("zh-Hant", "繁體中文"),
    ("ja", "日本語"),
    ("en", "English"),
)

_SUPPORTED = ("en", "zh-Hans", "zh-Hant", "ja")
_FALLBACK = "en"

# key -> {lang: text}. English is the fallback for any missing entry.
STRINGS: dict[str, dict[str, str]] = {
    "tray.tooltip": {"en": "Kotonoha — lyrics overlay", "zh-Hans": "Kotonoha — 歌词浮窗",
                     "zh-Hant": "Kotonoha — 歌詞浮窗", "ja": "Kotonoha — 歌詞オーバーレイ"},
    "tray.lock": {"en": "Lock / click-through", "zh-Hans": "锁定 / 鼠标穿透",
                  "zh-Hant": "鎖定 / 滑鼠穿透", "ja": "ロック / クリック透過"},
    "tray.settings": {"en": "Settings…", "zh-Hans": "设置…", "zh-Hant": "設定…", "ja": "設定…"},
    "tray.quit": {"en": "Quit", "zh-Hans": "退出", "zh-Hant": "結束", "ja": "終了"},

    "overlay.locked": {"en": "Locked (click-through) — click to unlock & drag",
                       "zh-Hans": "已锁定（鼠标穿透）— 点击解锁可拖动",
                       "zh-Hant": "已鎖定（滑鼠穿透）— 點擊解鎖可拖動",
                       "ja": "ロック中（クリック透過）— クリックで解除して移動"},
    "overlay.unlocked": {"en": "Unlocked (draggable) — click to lock & pass through",
                         "zh-Hans": "已解锁（可拖动）— 点击锁定并穿透",
                         "zh-Hant": "已解鎖（可拖動）— 點擊鎖定並穿透",
                         "ja": "解除中（移動可）— クリックでロックして透過"},
    "overlay.settings": {"en": "Settings", "zh-Hans": "设置", "zh-Hant": "設定", "ja": "設定"},
    "overlay.quit": {"en": "Quit", "zh-Hans": "退出", "zh-Hant": "結束", "ja": "終了"},
    "overlay.idle": {"en": "♪ Waiting for music…", "zh-Hans": "♪ 等待音乐…",
                      "zh-Hant": "♪ 等待音樂…", "ja": "♪ 音楽を待っています…"},
    "overlay.offset.earlier": {"en": "Advance lyrics by 100 ms", "zh-Hans": "歌词提前 100 毫秒",
                                "zh-Hant": "歌詞提前 100 毫秒", "ja": "歌詞を 100 ms 早める"},
    "overlay.offset.later": {"en": "Delay lyrics by 100 ms", "zh-Hans": "歌词延后 100 毫秒",
                              "zh-Hant": "歌詞延後 100 毫秒", "ja": "歌詞を 100 ms 遅らせる"},
    "overlay.offset.ahead": {"en": "Lyrics: {amount} ahead", "zh-Hans": "歌词：提前 {amount}",
                              "zh-Hant": "歌詞：提前 {amount}", "ja": "歌詞: {amount} 早め"},
    "overlay.offset.behind": {"en": "Lyrics: {amount} behind", "zh-Hans": "歌词：延后 {amount}",
                               "zh-Hant": "歌詞：延後 {amount}", "ja": "歌詞: {amount} 遅れ"},
    "overlay.offset.zero": {"en": "Lyrics: 0 ms", "zh-Hans": "歌词：0 毫秒",
                             "zh-Hant": "歌詞：0 毫秒", "ja": "歌詞: 0 ms"},
    "overlay.offset.ms": {"en": "{value} ms", "zh-Hans": "{value} 毫秒",
                           "zh-Hant": "{value} 毫秒", "ja": "{value} ms"},
    "overlay.offset.s": {"en": "{value} s", "zh-Hans": "{value} 秒",
                          "zh-Hant": "{value} 秒", "ja": "{value} 秒"},

    "settings.title": {"en": "Kotonoha Settings", "zh-Hans": "Kotonoha 设置",
                       "zh-Hant": "Kotonoha 設定", "ja": "Kotonoha 設定"},
    "tab.text": {"en": "Text", "zh-Hans": "文字", "zh-Hant": "文字", "ja": "テキスト"},
    "tab.panel": {"en": "Panel", "zh-Hans": "面板", "zh-Hant": "面板", "ja": "パネル"},
    "tab.effects": {"en": "Effects", "zh-Hans": "特效", "zh-Hant": "特效", "ja": "エフェクト"},
    "tab.lyrics": {"en": "Lyrics", "zh-Hans": "歌词", "zh-Hant": "歌詞", "ja": "歌詞"},
    "tab.position": {"en": "Position", "zh-Hans": "位置", "zh-Hant": "位置", "ja": "位置"},
    "tab.sources": {"en": "Sources", "zh-Hans": "来源", "zh-Hant": "來源", "ja": "ソース"},
    "tab.general": {"en": "General", "zh-Hans": "通用", "zh-Hant": "通用", "ja": "一般"},
    "tab.icon": {"en": "Icon", "zh-Hans": "图标", "zh-Hant": "圖示", "ja": "アイコン"},

    "set.tray_icon": {"en": "Tray icon", "zh-Hans": "托盘图标", "zh-Hant": "系統匣圖示", "ja": "トレイアイコン"},
    "set.tray_icon_hint": {"en": "Shown in the system tray. White or black suit a dark or light panel.",
                           "zh-Hans": "显示在系统托盘。白色/黑色分别适合深色/浅色任务栏。",
                           "zh-Hant": "顯示在系統匣。白色/黑色分別適合深色/淺色工作列。",
                           "ja": "システムトレイに表示。白/黒はダーク/ライトのパネルに合います。"},
    "set.window_icon": {"en": "Window icon", "zh-Hans": "窗口图标", "zh-Hant": "視窗圖示", "ja": "ウィンドウアイコン"},
    "set.window_icon_hint": {"en": "Shown in the taskbar and window switcher.",
                             "zh-Hans": "显示在任务栏和窗口切换器。",
                             "zh-Hant": "顯示在工作列與視窗切換器。",
                             "ja": "タスクバーとウィンドウスイッチャーに表示されます。"},
    "set.font_family": {"en": "Font", "zh-Hans": "字体", "zh-Hant": "字型", "ja": "フォント"},
    "set.font_style": {"en": "Style", "zh-Hans": "样式", "zh-Hant": "樣式", "ja": "スタイル"},
    "set.font_size": {"en": "Main line size", "zh-Hans": "主歌词字号",
                      "zh-Hant": "主歌詞字級", "ja": "メイン行のサイズ"},
    "set.context_font_size": {"en": "Context line size", "zh-Hans": "上下句字号",
                              "zh-Hant": "上下句字級", "ja": "前後の行のサイズ"},
    "set.translation_font_size": {"en": "Translation size", "zh-Hans": "翻译字号",
                                  "zh-Hant": "翻譯字級", "ja": "翻訳のサイズ"},
    "set.opacity": {"en": "Panel opacity", "zh-Hans": "面板不透明度",
                    "zh-Hant": "面板不透明度", "ja": "パネル不透明度"},
    "set.panel_style": {"en": "Panel style", "zh-Hans": "面板样式", "zh-Hant": "面板樣式", "ja": "パネルの種類"},
    "set.panel_size": {"en": "Panel size", "zh-Hans": "面板大小", "zh-Hant": "面板大小", "ja": "パネルサイズ"},
    "set.long_lines": {"en": "Long lines", "zh-Hans": "长歌词", "zh-Hant": "長歌詞", "ja": "長い歌詞"},
    "overflow.scroll": {"en": "Scroll", "zh-Hans": "滚动", "zh-Hant": "捲動", "ja": "スクロール"},
    "overflow.wrap": {"en": "Wrap", "zh-Hans": "换行", "zh-Hant": "換行", "ja": "折り返し"},
    "panelsize.fit": {"en": "Fit to text", "zh-Hans": "随文字宽度",
                      "zh-Hant": "隨文字寬度", "ja": "文字幅に合わせる"},
    "panelsize.fixed": {"en": "Fixed width", "zh-Hans": "固定宽度", "zh-Hant": "固定寬度", "ja": "固定幅"},
    "set.panel_width": {"en": "Panel width", "zh-Hans": "面板宽度", "zh-Hant": "面板寬度", "ja": "パネル幅"},
    "set.panel_size_hint": {
        "en": "Fixed width keeps the panel the same size no matter how long the line is; long lines scroll.",
        "zh-Hans": "固定宽度让面板大小不随歌词长短变化；过长的歌词会滚动显示。",
        "zh-Hant": "固定寬度讓面板大小不隨歌詞長短變化；過長的歌詞會捲動顯示。",
        "ja": "固定幅にすると歌詞の長さに関わらずパネルの大きさが一定になります（長い行はスクロール）。",
    },
    "set.panel.pill": {"en": "Black panel", "zh-Hans": "黑色面板", "zh-Hant": "黑色面板", "ja": "黒パネル"},
    "set.panel.white": {"en": "White panel", "zh-Hans": "白色面板", "zh-Hant": "白色面板", "ja": "白パネル"},
    "set.panel.frost": {"en": "Frosted glass", "zh-Hans": "毛玻璃面板",
                        "zh-Hant": "毛玻璃面板", "ja": "すりガラス"},
    "set.panel.text": {"en": "No panel", "zh-Hans": "无面板", "zh-Hant": "無面板", "ja": "パネルなし"},
    "set.panel_tint": {"en": "Panel follows accent color", "zh-Hans": "面板颜色跟随强调色",
                       "zh-Hant": "面板顏色跟隨強調色", "ja": "パネル色をアクセントに合わせる"},
    "set.panel_hint": {
        "en": "Frosted glass needs a compositor that can blur; elsewhere it falls back to a translucent panel. "
              "Each panel style keeps its own opacity (black can go fully transparent, frosted to pure blur).",
        "zh-Hans": "毛玻璃需要合成器支持背景模糊；其他环境回退为半透明面板。每种面板样式各自记住不透明度"
                   "（黑色可全透明，毛玻璃可纯模糊）。",
        "zh-Hant": "毛玻璃需要合成器支援背景模糊；其他環境回退為半透明面板。每種面板樣式各自記住不透明度"
                   "（黑色可全透明，毛玻璃可純模糊）。",
        "ja": "すりガラスは背景ぼかし対応のコンポジタが必要（他環境では半透明パネルに）。"
              "不透明度はスタイルごとに保持（黒は完全透明、すりガラスは純ぼかしまで）。",
    },
    "set.fx_animate": {"en": "Animations", "zh-Hans": "动画", "zh-Hant": "動畫", "ja": "アニメーション"},
    "set.fx_transition": {"en": "Line transition", "zh-Hans": "换行动画",
                          "zh-Hant": "換行動畫", "ja": "行の切替効果"},
    "fxtrans.fade": {"en": "Fade", "zh-Hans": "淡入", "zh-Hant": "淡入", "ja": "フェード"},
    "fxtrans.rise": {"en": "Rise", "zh-Hans": "上浮", "zh-Hant": "上浮", "ja": "ライズ"},
    "fxtrans.slide": {"en": "Slide", "zh-Hans": "滑入", "zh-Hant": "滑入", "ja": "スライド"},
    "fxtrans.zoom": {"en": "Zoom", "zh-Hans": "缩放", "zh-Hant": "縮放", "ja": "ズーム"},
    "set.fx_glow": {"en": "Glow on the active line", "zh-Hans": "当前行发光",
                    "zh-Hant": "當前行發光", "ja": "現在行のグロー"},
    "set.fx_word_pop": {"en": "Highlight the current word", "zh-Hans": "突出正在唱的字词",
                        "zh-Hant": "突出正在唱的字詞", "ja": "歌っている語を強調"},
    "set.fx_intensity": {"en": "Effect intensity", "zh-Hans": "特效强度",
                         "zh-Hant": "特效強度", "ja": "エフェクトの強さ"},
    "fxintensity.subtle": {"en": "Subtle", "zh-Hans": "轻微", "zh-Hant": "輕微", "ja": "控えめ"},
    "fxintensity.expressive": {"en": "Expressive", "zh-Hans": "明显", "zh-Hant": "明顯", "ja": "はっきり"},
    "set.accent": {"en": "Accent color", "zh-Hans": "强调色", "zh-Hant": "強調色", "ja": "アクセント色"},
    "set.accent.custom": {"en": "Custom", "zh-Hans": "自定义", "zh-Hant": "自訂", "ja": "カスタム"},
    "accent.pink": {"en": "Pink", "zh-Hans": "粉", "zh-Hant": "粉紅", "ja": "ピンク"},
    "accent.red": {"en": "Red", "zh-Hans": "红", "zh-Hant": "紅", "ja": "レッド"},
    "accent.orange": {"en": "Orange", "zh-Hans": "橙", "zh-Hant": "橙", "ja": "オレンジ"},
    "accent.yellow": {"en": "Yellow", "zh-Hans": "黄", "zh-Hant": "黃", "ja": "イエロー"},
    "accent.green": {"en": "Green", "zh-Hans": "绿", "zh-Hant": "綠", "ja": "グリーン"},
    "accent.teal": {"en": "Teal", "zh-Hans": "青绿", "zh-Hant": "青綠", "ja": "ティール"},
    "accent.cyan": {"en": "Cyan", "zh-Hans": "青蓝", "zh-Hant": "青藍", "ja": "シアン"},
    "accent.blue": {"en": "Blue", "zh-Hans": "蓝", "zh-Hant": "藍", "ja": "ブルー"},
    "accent.purple": {"en": "Purple", "zh-Hans": "紫", "zh-Hant": "紫", "ja": "パープル"},
    "accent.white": {"en": "White", "zh-Hans": "白", "zh-Hant": "白", "ja": "ホワイト"},
    "set.accent.pick": {"en": "Custom…", "zh-Hans": "自定义…", "zh-Hant": "自訂…", "ja": "カスタム…"},
    "set.karaoke": {"en": "Word-by-word highlight", "zh-Hans": "逐字高亮",
                    "zh-Hant": "逐字高亮", "ja": "文字単位ハイライト"},
    "set.lead": {"en": "Sync offset", "zh-Hans": "同步偏移", "zh-Hant": "同步偏移", "ja": "同期オフセット"},
    "set.lead.tip": {"en": "Positive advances lyrics (compensates latency), negative delays them.",
                     "zh-Hans": "正值让歌词提前（补偿延迟），负值让歌词滞后。",
                     "zh-Hant": "正值讓歌詞提前（補償延遲），負值讓歌詞延後。",
                     "ja": "正の値で歌詞を早め（遅延を補正）、負の値で遅らせます。"},
    "set.lyrics_display_mode": {"en": "Lyrics display", "zh-Hans": "歌词显示",
                                "zh-Hant": "歌詞顯示", "ja": "歌詞の表示"},
    "displaymode.both": {"en": "Original & translation", "zh-Hans": "原文与翻译",
                         "zh-Hant": "原文與翻譯", "ja": "原文と翻訳"},
    "displaymode.original": {"en": "Original only", "zh-Hans": "仅原文",
                             "zh-Hant": "僅原文", "ja": "原文のみ"},
    "displaymode.translation": {"en": "Translation only", "zh-Hans": "仅翻译",
                                "zh-Hant": "僅翻譯", "ja": "翻訳のみ"},
    "set.context_lines": {"en": "Context lines on each side", "zh-Hans": "上下文行数（每侧）",
                          "zh-Hant": "上下文行數（每側）", "ja": "前後それぞれの行数"},
    "set.context_lines_hint": {
        "en": "0 shows only the current line. Default: 1 per side; larger counts are supported.",
        "zh-Hans": "0 表示仅显示当前行，默认上下一行，可输入更多。",
        "zh-Hant": "0 表示僅顯示目前行，預設上下一行，可輸入更多。",
        "ja": "0 は現在の行のみ表示。既定は前後各1行で、行数は増やせます。",
    },
    "set.context_blur": {"en": "Context blur", "zh-Hans": "上下文模糊程度",
                         "zh-Hant": "上下文模糊程度", "ja": "前後の行のぼかし"},
    "set.context_blur_hint": {
        "en": "0% disables blur. Farther lines blur more; scrolling follows the animation setting.",
        "zh-Hans": "0% 关闭虚化，越远的行越模糊；换行滚动跟随动画开关。",
        "zh-Hant": "0% 關閉虛化，越遠的行越模糊；換行捲動跟隨動畫開關。",
        "ja": "0% でぼかしを無効化。遠い行ほどぼかし、スクロールはアニメーション設定に従います。",
    },
    "set.position": {"en": "Screen edge", "zh-Hans": "屏幕边缘", "zh-Hant": "螢幕邊緣", "ja": "画面の端"},
    "set.top": {"en": "Top", "zh-Hans": "顶部", "zh-Hant": "頂部", "ja": "上"},
    "set.bottom": {"en": "Bottom", "zh-Hans": "底部", "zh-Hant": "底部", "ja": "下"},
    "set.margin_edge": {"en": "Distance from edge", "zh-Hans": "距边缘距离",
                        "zh-Hant": "距邊緣距離", "ja": "端からの距離"},
    "set.margin_x": {"en": "Horizontal offset", "zh-Hans": "水平偏移",
                     "zh-Hant": "水平偏移", "ja": "水平オフセット"},
    "set.passthrough": {"en": "Click-through by default (locked)", "zh-Hans": "默认鼠标穿透（锁定）",
                        "zh-Hant": "預設滑鼠穿透（鎖定）", "ja": "既定でクリック透過（ロック）"},
    "set.box_hint": {
        "en": "The overlay sits inside a transparent band; unlock it to drag the whole thing. "
              "Its size, background, and fonts are set in the Appearance tab.",
        "zh-Hans": "浮窗位于一块透明区域内，解锁后可拖动整体位置。大小、背景和字体在「外观」标签页设置。",
        "zh-Hant": "浮窗位於一塊透明區域內，解鎖後可拖動整體位置。大小、背景與字型在「外觀」分頁設定。",
        "ja": "オーバーレイは透明な帯の中にあり、ロックを解除するとドラッグで全体を移動できます。"
              "サイズ・背景・フォントは「外観」タブで設定します。",
    },
    "set.sources_hint": {
        "en": "Lyric source priority: top to bottom, the first one with lyrics wins. "
              "Drag to reorder, uncheck to disable.",
        "zh-Hans": "歌词来源优先级：从上到下，第一个有歌词的就用它。拖动排序，取消勾选即禁用。",
        "zh-Hant": "歌詞來源優先級：從上到下，第一個有歌詞的就用它。拖動排序，取消勾選即停用。",
        "ja": "歌詞ソースの優先順位：上から順に、最初に歌詞が見つかったものを使用。"
              "ドラッグで並べ替え、チェックを外すと無効。",
    },
    "set.lyrics_sources": {
        "en": "Lyric lookup sources", "zh-Hans": "歌词查询来源",
        "zh-Hant": "歌詞查詢來源", "ja": "歌詞検索ソース",
    },
    "set.display_sources": {
        "en": "Display sources", "zh-Hans": "显示来源",
        "zh-Hant": "顯示來源", "ja": "表示ソース",
    },
    "set.display_sources_hint": {
        "en": "Choose which integrations may publish to the overlay. When MPRIS is unavailable, "
              "the first enabled source with matching lyrics owns the display.",
        "zh-Hans": "选择哪些集成可以发布到浮窗。MPRIS 不可用时，第一个有匹配歌词的启用来源拥有显示权。",
        "zh-Hant": "選擇哪些整合可以發佈到浮窗。MPRIS 不可用時，第一個有匹配歌詞的啟用來源擁有顯示權。",
        "ja": "オーバーレイに表示できる連携を選択します。MPRIS が利用できない場合、"
              "歌詞が一致する最初の有効なソースが表示を所有します。",
    },
    "set.cider_token": {
        "en": "Cider API token",
        "zh-Hans": "Cider API Token",
        "zh-Hant": "Cider API Token",
        "ja": "Cider API トークン",
    },
    "set.cider_token_hint": {
        "en": "Optional. Stored in config.json. Leave empty when Cider does not require authentication.",
        "zh-Hans": "可选。Token 保存在 config.json 中；Cider 未启用认证时留空即可。",
        "zh-Hant": "可選。Token 保存在 config.json 中；Cider 未啟用驗證時留空即可。",
        "ja": "任意。config.json に保存されます。Cider の認証が不要な場合は空欄にします。",
    },
    "set.player": {
        "en": "MPRIS players", "zh-Hans": "MPRIS 播放器", "zh-Hant": "MPRIS 播放器", "ja": "MPRIS プレーヤー",
    },
    "player.offline": {
        "en": " (not running)", "zh-Hans": "（未运行）", "zh-Hant": "（未執行）", "ja": "（未起動）",
    },
    "player.none_detected": {
        "en": "No MPRIS players detected — start a player and click Refresh",
        "zh-Hans": "未检测到 MPRIS 播放器 — 启动播放器后点击刷新",
        "zh-Hant": "未偵測到 MPRIS 播放器 — 啟動播放器後點擊重新整理",
        "ja": "MPRIS プレーヤーが見つかりません — 再生を開始して更新をクリックしてください",
    },
    "btn.refresh_players": {
        "en": "Refresh", "zh-Hans": "刷新", "zh-Hant": "重新整理", "ja": "更新",
    },
    "btn.remove_player": {
        "en": "Remove", "zh-Hans": "移除", "zh-Hant": "移除", "ja": "削除",
    },
    "player.status.playing": {"en": "Playing", "zh-Hans": "播放中", "zh-Hant": "播放中", "ja": "再生中"},
    "player.status.paused": {"en": "Paused", "zh-Hans": "已暂停", "zh-Hant": "已暫停", "ja": "一時停止"},
    "player.status.stopped": {"en": "Stopped", "zh-Hans": "已停止", "zh-Hant": "已停止", "ja": "停止"},
    "player.track_artist": {
        "en": " by {artist}", "zh-Hans": " - {artist}", "zh-Hant": " - {artist}", "ja": " - {artist}",
    },
    # Marks the row automatic selection is currently on. Reusing the word "automatic"
    # here made it read as a second copy of the "Automatic" row above it.
    "player.automatic": {"en": "Current", "zh-Hans": "当前", "zh-Hant": "目前", "ja": "現在"},
    "player.status.unknown": {"en": "Unknown", "zh-Hans": "未知", "zh-Hant": "未知", "ja": "不明"},
    "set.player_hint": {
        "en": "Detected MPRIS players appear automatically. Drag to prioritize when multiple players "
              "are active; uncheck to ignore a player. Unlisted players stay enabled below prioritized ones.",
        "zh-Hans": "自动检测运行中的 MPRIS 播放器。多个播放器同时播放时按拖拽顺序优先；"
                   "取消勾选可忽略该播放器。未列出的新播放器默认启用并排在最后。",
        "zh-Hant": "自動偵測執行中的 MPRIS 播放器。多個播放器同時播放時依拖曳順序優先；"
                   "取消勾選可忽略該播放器。未列出的新播放器預設啟用並排在最後。",
        "ja": "検出された MPRIS プレーヤーが自動的に表示されます。複数再生時はドラッグ順で優先され、"
              "チェックを外すと無視します。リスト外の新しいプレーヤーは既定で有効になり、優先項目の後に続きます。",
    },
    "src.amll": {"en": "AMLL TTML DB", "zh-Hans": "AMLL TTML DB", "zh-Hant": "AMLL TTML DB", "ja": "AMLL TTML DB"},
    "src.netease": {"en": "Netease", "zh-Hans": "网易云", "zh-Hant": "網易雲", "ja": "网易云"},
    "src.lrclib": {"en": "lrclib", "zh-Hans": "lrclib", "zh-Hant": "lrclib", "ja": "lrclib"},
    "src.kugou": {"en": "Kugou", "zh-Hans": "酷狗", "zh-Hant": "酷狗", "ja": "酷狗（Kugou）"},
    "src.cider": {"en": "Cider", "zh-Hans": "Cider", "zh-Hant": "Cider", "ja": "Cider"},
    "src.qqmusic": {"en": "QQ Music", "zh-Hans": "QQ 音乐", "zh-Hant": "QQ 音樂", "ja": "QQ 音楽"},
    "src.display.mpris": {"en": "MPRIS", "zh-Hans": "MPRIS", "zh-Hant": "MPRIS", "ja": "MPRIS"},
    "src.display.cider": {"en": "Cider API", "zh-Hans": "Cider API", "zh-Hant": "Cider API", "ja": "Cider API"},
    "src.display.adapter": {
        "en": "External adapters", "zh-Hans": "外部适配器",
        "zh-Hant": "外部適配器", "ja": "外部アダプター",
    },
    "set.prefer_best": {
        "en": "Prefer best-matching lyrics",
        "zh-Hans": "优先匹配最佳歌词",
        "zh-Hant": "優先匹配最佳歌詞",
        "ja": "最も一致する歌詞を優先",
    },
    "set.prefer_best_hint": {
        "en": "Query the enabled sources at the same time and keep the highest-confidence "
              "match, preferring word timing on a tie, then your order. Enabled by default. "
              "Off = stop at the first source that has lyrics.",
        "zh-Hans": "默认开启：同时查询已启用的来源，优先最高匹配度；相同时优先逐字歌词，再按你的排序。"
                   "关闭则按顺序取第一个有歌词的来源。",
        "zh-Hant": "預設開啟：同時查詢已啟用的來源，優先最高匹配度；相同時優先逐字歌詞，再按你的排序。"
                   "關閉則按順序取第一個有歌詞的來源。",
        "ja": "デフォルトで有効。有効なソースを同時に照会し、最も確度の高い一致を採用。"
              "同点なら単語単位の歌詞を優先し、次に指定順で選択。"
              "オフにすると最初に歌詞が見つかったソースで停止。",
    },
    "set.fuzzy_match": {
        "en": "Loose matching for noisy titles",
        "zh-Hans": "宽松匹配嘈杂标题",
        "zh-Hant": "寬鬆匹配雜亂標題",
        "ja": "雑多なタイトルを緩く照合",
    },
    "set.fuzzy_match_hint": {
        "en": "Salvage cluttered browser titles by stripping brackets (【HD】, [歌詞]), "
              "quality tags and channel names, then searching the cleaned name. "
              "Off = match the title exactly as reported.",
        "zh-Hans": "清理浏览器的杂乱标题：去掉括号（【HD】、[歌词]）、画质标签和频道名后再搜索。"
                   "关闭则严格按上报的标题匹配。",
        "zh-Hant": "清理瀏覽器的雜亂標題：去掉括號（【HD】、[歌詞]）、畫質標籤與頻道名後再搜尋。"
                   "關閉則嚴格按回報的標題匹配。",
        "ja": "ブラウザの雑多なタイトルから括弧（【HD】・[歌詞]）・画質タグ・チャンネル名を"
              "取り除いて検索。オフにすると報告どおりのタイトルで照合。",
    },
    "set.cache_enabled": {
        "en": "Enable local lyrics cache",
        "zh-Hans": "启用本地歌词缓存",
        "zh-Hant": "啟用本地歌詞快取",
        "ja": "ローカル歌詞キャッシュを有効化",
    },
    "btn.clear_cache": {
        "en": "Clear lyrics cache",
        "zh-Hans": "清除歌词缓存",
        "zh-Hant": "清除歌詞快取",
        "ja": "歌詞キャッシュを消去",
    },
    "set.lyrics_script": {"en": "Convert lyrics", "zh-Hans": "歌词转换",
                          "zh-Hant": "歌詞轉換", "ja": "歌詞変換"},
    "lyricscript.off": {"en": "Don't convert", "zh-Hans": "不转换", "zh-Hant": "不轉換", "ja": "変換しない"},
    "lyricscript.hans": {"en": "To Simplified", "zh-Hans": "转为简体",
                         "zh-Hant": "轉為簡體", "ja": "簡体字に"},
    "lyricscript.hant": {"en": "To Traditional", "zh-Hans": "转为繁体",
                         "zh-Hant": "轉為繁體", "ja": "繁体字に"},
    "set.interlude_style": {"en": "Interlude marker", "zh-Hans": "间奏标记",
                            "zh-Hant": "間奏標記", "ja": "間奏の表示"},
    "set.interlude.dots": {"en": "Filling dots", "zh-Hans": "渐亮圆点",
                           "zh-Hant": "漸亮圓點", "ja": "点が増える"},
    "set.interlude.symbol": {"en": "Still note", "zh-Hans": "静态音符",
                             "zh-Hant": "靜態音符", "ja": "音符のまま"},
    "set.interlude_countdown": {"en": "Interlude countdown", "zh-Hans": "间奏倒计时",
                                "zh-Hant": "間奏倒數", "ja": "間奏のカウントダウン"},
    "set.interlude.count_off": {"en": "None", "zh-Hans": "不显示", "zh-Hant": "不顯示", "ja": "表示しない"},
    "set.interlude.count_percent": {"en": "Percent", "zh-Hans": "百分比", "zh-Hant": "百分比", "ja": "パーセント"},
    "set.interlude.count_seconds": {"en": "Seconds left", "zh-Hans": "剩余秒数",
                                    "zh-Hant": "剩餘秒數", "ja": "残り秒数"},
    "set.interlude_hint": {
        "en": "Shown where a song has no words: the run-up to the first line, "
              "an instrumental break, and after the last line.",
        "zh-Hans": "在歌曲没有歌词的位置显示：第一句之前、间奏，以及最后一句之后。",
        "zh-Hant": "在歌曲沒有歌詞的位置顯示：第一句之前、間奏，以及最後一句之後。",
        "ja": "歌詞がない箇所に表示します。最初の行の前、間奏、最後の行の後。",
    },
    "set.lyrics_script_hint": {"en": "Convert the displayed lyrics between Simplified and Traditional "
                                     "(display only; best-effort).",
                               "zh-Hans": "把显示的歌词在简体与繁体之间转换（仅影响显示，尽力而为）。",
                               "zh-Hant": "把顯示的歌詞在簡體與繁體之間轉換（僅影響顯示，盡力而為）。",
                               "ja": "表示する歌詞を簡体字／繁体字に変換します（表示のみ、ベストエフォート）。"},
    "set.language": {"en": "Language", "zh-Hans": "语言", "zh-Hant": "語言", "ja": "言語"},
    "set.language_hint": {"en": "Takes effect after restart.", "zh-Hans": "重启后生效。",
                          "zh-Hant": "重啟後生效。", "ja": "再起動後に反映されます。"},
    "set.theme": {"en": "Theme", "zh-Hans": "主题", "zh-Hant": "主題", "ja": "テーマ"},
    "theme.auto": {"en": "Follow system", "zh-Hans": "跟随系统",
                   "zh-Hant": "跟隨系統", "ja": "システムに従う"},
    "theme.light": {"en": "Light", "zh-Hans": "浅色", "zh-Hant": "淺色", "ja": "ライト"},
    "theme.dark": {"en": "Dark", "zh-Hans": "深色", "zh-Hant": "深色", "ja": "ダーク"},
    "set.frost_window": {"en": "Frosted-glass window", "zh-Hans": "毛玻璃窗口",
                         "zh-Hant": "毛玻璃視窗", "ja": "すりガラスウィンドウ"},
    "set.frost_window_hint": {"en": "Frosted glass needs a compositor that can blur; a solid window elsewhere.",
                              "zh-Hans": "毛玻璃需要合成器支持背景模糊；其他环境为不透明窗口。",
                              "zh-Hant": "毛玻璃需要合成器支援背景模糊；其他環境為不透明視窗。",
                              "ja": "すりガラスは背景ぼかしに対応したコンポジタが必要（他環境では不透明ウィンドウ）。"},
    "set.frost_window.no_session": {
        "en": "Unavailable: frosted glass needs a Wayland session.",
        "zh-Hans": "不可用：毛玻璃需要 Wayland 会话。",
        "zh-Hant": "無法使用：毛玻璃需要 Wayland 工作階段。",
        "ja": "利用不可: すりガラスには Wayland セッションが必要です。",
    },
    "set.frost_window.no_bridge": {
        "en": "Unavailable: the native bridge did not load.",
        "zh-Hans": "不可用：本地桥接未能加载。",
        "zh-Hant": "無法使用：原生橋接未能載入。",
        "ja": "利用不可: ネイティブブリッジを読み込めませんでした。",
    },
    "set.frost_window.no_protocol": {
        "en": "Unavailable: this compositor offers no backdrop-blur protocol.",
        "zh-Hans": "不可用：该合成器未提供背景模糊协议。",
        "zh-Hant": "無法使用：該合成器未提供背景模糊協定。",
        "ja": "利用不可: このコンポジタは背景ぼかしプロトコルを提供していません。",
    },
    "set.frost_window.no_build": {
        "en": "Unavailable: this build has no blur support.",
        "zh-Hans": "不可用：此构建未包含模糊支持。",
        "zh-Hant": "無法使用：此建置未包含模糊支援。",
        "ja": "利用不可: このビルドはぼかしに対応していません。",
    },
    "set.settings_opacity": {"en": "Window opacity", "zh-Hans": "窗口不透明度",
                             "zh-Hant": "視窗不透明度", "ja": "ウィンドウの不透明度"},
    "btn.restart": {"en": "Restart now", "zh-Hans": "立即重启",
                    "zh-Hant": "立即重啟", "ja": "今すぐ再起動"},
    "btn.ok": {"en": "OK", "zh-Hans": "确定", "zh-Hant": "確定", "ja": "OK"},
    "btn.cancel": {"en": "Cancel", "zh-Hans": "取消", "zh-Hant": "取消", "ja": "キャンセル"},
    "btn.close": {"en": "Close", "zh-Hans": "关闭", "zh-Hant": "關閉", "ja": "閉じる"},
    "btn.apply": {"en": "Apply", "zh-Hans": "应用", "zh-Hant": "套用", "ja": "適用"},
    "btn.reset_tab": {"en": "Reset tab", "zh-Hans": "重置本页", "zh-Hant": "重設本頁", "ja": "タブを既定に"},
}

STRINGS.update(CACHE_STRINGS)
STRINGS.update(SEARCH_STRINGS)
STRINGS.update(TRANSLATION_STRINGS)


def resolve_ui_language(value: str | None) -> str:
    if not value or value == "auto":
        lang = system_translation_language()
    else:
        lang = normalize_to_apple_tag(value)
    return lang if lang in _SUPPORTED else _FALLBACK


class Translator:
    """Translate UI keys using language state owned by one UI composition."""

    def __init__(self, language: str | None = None) -> None:
        self._language = resolve_ui_language(language)

    @property
    def language(self) -> str:
        """Return the currently selected normalized language tag."""
        return self._language

    def set_language(self, value: str | None) -> None:
        """Replace the language used by subsequent translations."""
        self._language = resolve_ui_language(value)

    def text(self, key: str) -> str:
        """Return a localized string, falling back to English or the key."""
        entry = STRINGS.get(key)
        if entry is None:
            return key
        return entry.get(self._language) or entry.get(_FALLBACK) or key
