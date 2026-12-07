"""English texts. Same keys and fields as es.py (validated on import)."""

STRINGS: dict[str, str] = {
    # Game
    "game.title": "The Last Watchman",
    "game.subtitle": "The necropolis stole the dawn. One lantern remains",
    "game.controls": "Arrows: move · Q, W, E: skills · Esc or P: pause",
    "game.controls.touch": "Drag to move · tap the buttons: skills and pause",
    "touch.rotate": "Turn your phone",
    "touch.rotate_hint": "The game is played in landscape",
    "language.name": "English",
    # Main menu
    "menu.continue": "Continue (stage {game_level} · player {player_level})",
    "menu.play": "Play",
    "menu.new_game": "New game",
    "menu.shop": "Shop",
    "menu.story": "Story",
    # Intro (game/intro.py, canon in docs/historia.md): "\n" breaks the line
    "intro.1": (
        "The late nineteenth century. In the town beside the graveyard, the watchman "
        "lights the lamps, calls the hours and guards the sleep of the living."
    ),
    "intro.2": (
        "One night, morning never came.\nThe necropolis stole the dawn, and its heart keeps it."
    ),
    "intro.3": "The mist put out the lamps.\nThe dead rose.",
    "intro.4": (
        "The last ember of dawn fell into his lantern.\n"
        "When the watchman calls an hour, the flame awakens it."
    ),
    "intro.5": (
        "The watchmen before him wrote in the watch book. None came back.\nHe is the last."
    ),
    "intro.hint": "Press any key or click to skip",
    "menu.language": "Language: {name}",
    "menu.tutorial": "Replay tutorial",
    "menu.start_level": " < stage {level} >",
    "menu.coins": "Coins: {coins}",
    "menu.hint": "Click or Enter to choose · T: shop · L: language · M: mute music",
    "menu.hint.touch": "Tap a button to choose",
    # New game?
    "confirm.title": "Start over?",
    "confirm.cancel": "Cancel",
    "confirm.confirm": "Erase and start",
    "confirm.erased": "Your checkpoint and player progress will be erased.",
    "confirm.kept": "Coins and shop upgrades are kept.",
    # Pause
    "pause.title": "PAUSED",
    "pause.resume": "Resume",
    "pause.upgrades": "Upgrades ({count})",
    "pause.shop": "Shop",
    "pause.menu": "Back to menu",
    "pause.hint": "Esc or P to resume · going back to the menu keeps the coins you found",
    "pause.hint.touch": "Going back to the menu keeps the coins you found",
    "music.volume": "Music: {percent} %",
    "music.muted": "Music: muted (M)",
    # Game over
    "game_over.title": "YOU FELL",
    "game_over.countdown": "Restarting in {seconds}…",
    "game_over.hint": "Esc: menu · R or Enter: go now · T: shop",
    "game_over.hint.touch": "Tap the screen to go now",
    "summary.time": "Time survived: {time}",
    "summary.game_level": "Stage reached: {level}",
    "summary.player_level": "Player level: {level}",
    "summary.kills": "Enemies slain: {kills}",
    "summary.coins": "Coins earned: {coins}  (total: {total})",
    # HUD
    "hud.player_level": "Player level {level}",
    "hud.game_level": "Stage {level}",
    "level_up.banner": "Level {level}!",
    "level_break.title": "Stage {level}",
    "hud.checkpoint": "Checkpoint reached",
    "hud.pending": "+{count}",
    # Level up
    "level_up.title": "Pending upgrades: {count}",
    "level_up.hint": "Pick an upgrade: click, 1/2/3 or arrows + Enter · Esc: pause",
    "level_up.hint.touch": "Tap an upgrade to pick it",
    "card.level": "Level {level} of {max}",
    "card.extra": "Bonus level",
    "card.extra_capped": "Bonus level (max {cap})",
    "card.filler": "Consolation",
    # Skills (game/skill_defs.py): .level is what each level adds besides damage
    "boss_reward.title": "Boss defeated!",
    "boss_reward.hint": "Pick a reward: click, 1/2/3 or arrows + Enter · Esc: pause",
    "boss_reward.hint.touch": "Tap a reward to pick it",
    "skill_level_up.title": "Skill up",
    "skill_level_up.hint": "Pick a skill to level up: click, 1/2/3 or arrows + Enter · Esc: pause",
    "skill_level_up.hint.touch": "Tap the skill to level up",
    "skill.new": "New skill",
    "skill.level_short": "Lv {level}",
    "skill.card.level": "Lv {level} to {next} · +{gain} % damage",
    "skill.coil.name": "Shock Coil",
    "skill.coil.desc": "The flame runs down the copper: chain lightning that stuns",
    "skill.coil.level": "jumps to {targets:.0f} more enemy",
    "skill.mortar.name": "Oil Mortar",
    "skill.mortar.desc": "Noon in a flask: it bursts in the crowd and leaves fire",
    "skill.mortar.level": "+{blast_radius:.0f} px blast, +{fire_radius:.0f} fire",
    "skill.bell.name": "Watchman's Bell",
    "skill.bell.desc": "The toll makes the dead tremble and shoves them back",
    "skill.bell.level": "+{knockback:.0f} push, +{radius:.0f} px wave",
    "welcome.title": "The watchman remembers his battles",
    "welcome.no_bosses": "No bosses beaten yet: you start with one skill",
    "welcome.one_boss": "You beat 1 boss: your skills come back to you",
    "welcome.bosses": "You beat {bosses} bosses: your skills come back to you",
    "welcome.keys_and": "{first} and {last}",
    "welcome.keys": "Use them with {keys} once charged · arrows move",
    "welcome.keys.touch": "Tap their buttons once charged · drag to move",
    "welcome.hint": "Enter or click to continue",
    "welcome.hint.touch": "Tap to continue",
    # Tutorial (game/tutorial_defs.py): {option} is the name of the pause menu button
    "tutorial.you": (
        "This is you. Move with the arrow keys; you shoot on your own, no aiming needed."
    ),
    "tutorial.enemy": (
        "This is an enemy: it hurts you if it touches you. Later you will meet enemies "
        "that attack in other ways."
    ),
    "tutorial.gem": "This is an experience gem. It drops when you kill an enemy: pick it up.",
    "tutorial.xp_bar": "Every gem fills your experience bar.",
    "tutorial.level": "When it is full, you level up. Your level is shown here.",
    "tutorial.level_up": "You leveled up! Pause with Esc.",
    "tutorial.open_upgrades": "Open “{option}”.",
    "tutorial.choose_upgrade": "Pick the upgrade you want.",
    "tutorial.coin": "This is a coin. Coins buy permanent upgrades in the shop.",
    "tutorial.coin_pause": "Pause with Esc.",
    "tutorial.open_shop": "Open “{option}”.",
    "tutorial.shop": "When you have enough coins, you can buy upgrades here.",
    "tutorial.hint": "Enter or Space: next · S: skip tutorial",
    "tutorial.hint_action": "S: skip tutorial",
    "tutorial.you.touch": (
        "This is you. Drag your finger to move; you shoot on your own, no aiming needed."
    ),
    "tutorial.level_up.touch": "You leveled up! Tap the pause button.",
    "tutorial.coin_pause.touch": "Tap the pause button.",
    "tutorial.hint.touch": "Tap to continue",
    "tutorial.hint_action.touch": "Do it to continue",
    "tutorial.skip": "Skip tutorial",
    # Level-up upgrades (game/upgrade_defs.py)
    "upgrade.damage.name": "Living Flame",
    "upgrade.damage.desc": "+{value:.0%} damage",
    "upgrade.fire_rate.name": "Quick Embers",
    "upgrade.fire_rate.desc": "+{value:.0%} fire rate",
    "upgrade.move_speed.name": "Watchman's Stride",
    "upgrade.move_speed.desc": "+{value:.0%} move speed",
    "upgrade.max_hp.name": "Endurance",
    "upgrade.max_hp.desc": "+{value:.0f} max HP (and heals {value:.0f})",
    "upgrade.pickup.name": "Soul Lantern",
    "upgrade.pickup.desc": "+{value:.0%} pickup radius",
    "upgrade.projectiles.name": "Twin Sparks",
    "upgrade.projectiles.desc": "+{value:.0f} spark per shot",
    "upgrade.regen.name": "Lantern Warmth",
    "upgrade.regen.desc": "Heals {value:.2g} HP per second",
    "upgrade.armor.name": "Wool Greatcoat",
    "upgrade.armor.desc": "-{value:.0%} damage taken",
    "upgrade.pierce.name": "Piercing Ember",
    "upgrade.pierce.desc": "Sparks pierce +{value:.0f} enemy",
    "filler.rest.name": "Breather",
    "filler.rest.desc": "Heals {heal} HP",
    "filler.purse.name": "Coin Purse",
    "filler.purse.desc": "+{coins} coins",
    # Shop (game/shop_defs.py)
    "shop.title": "SHOP",
    "shop.hint": "1-4 or Enter to buy · arrows to choose · T or Esc: menu",
    "shop.hint.touch": "Tap an upgrade to buy it",
    "shop.back": "Back",
    "shop.hint_run": "1-4 or Enter to buy · applies to this run right away · T or Esc: pause",
    "shop.hint_run.touch": "Tap an upgrade to buy it · applies to this run right away",
    "shop.level": "Level {level}",
    "shop.cost": "Cost: {cost}",
    "shop.max_hp.name": "Steady Heart",
    "shop.max_hp.desc": "+{value:.0f} max HP",
    "shop.damage.name": "Fresh Wick",
    "shop.damage.desc": "+{value:.0%} damage",
    "shop.move_speed.name": "Patrol Boots",
    "shop.move_speed.desc": "+{value:.0%} move speed",
    "shop.pickup.name": "Polished Glass",
    "shop.pickup.desc": "+{value:.0%} pickup radius",
    # Bosses (game/boss_defs.py): name = title + place
    "boss.intro": "Stage {level} · {tier}: {name}",
    "boss.tier.divine": "Divinity",
    "boss.tier.mega": "Mega boss",
    "boss.tier.super": "Super boss",
    "boss.tier.boss": "Boss",
    "boss.title.god": "God",
    "boss.title.goddess": "Goddess",
    "boss.title.deity": "Deity",
    "boss.title.archlich": "Archlich",
    "boss.title.lich_king": "Lich King",
    "boss.title.necromancer": "Supreme Necromancer",
    "boss.title.lord": "Lord",
    "boss.title.baron": "Baron",
    "boss.title.count": "Count",
    "boss.title.warden": "Warden",
    "boss.title.jailer": "Jailer",
    "boss.title.sentinel": "Sentinel",
    "boss.title.keeper": "Keeper",
    "boss.place.last_night": "of the Last Night",
    "boss.place.endless_wake": "of the Endless Wake",
    "boss.place.dawnless_mist": "of the Dawnless Mist",
    "boss.place.necropolis": "of the Necropolis",
    "boss.place.black_sepulchre": "of the Black Sepulchre",
    "boss.place.ossuaries": "of the Ossuaries",
    "boss.place.deep_crypts": "of the Deep Crypts",
    "boss.place.graveyard": "of the Graveyard",
    "boss.place.crypt": "of the Crypt",
    "boss.place.ossuary": "of the Ossuary",
    "boss.place.tombstones": "of the Tombstones",
    "boss.place.mausoleum": "of the Mausoleum",
    # Story rewards from bosses (game/chronicle.py, canon in docs/historia.md)
    "menu.book": "The Watch Book",
    "menu.record": "Record: level {level}",
    "menu.dawn": "The dawn is back. The watch goes on",
    "story.lantern": "A great lantern is lit ({lit} of {total})",
    "book.title": "The Watch Book",
    "book.page_title": "The Watch Book · level {level}",
    "book.position": "Page {index} of {total}",
    "book.hint": "Arrows: turn pages · click: next · Esc or click on the last: back",
    "book.page_hint": "Enter, Space or click to go on",
    "book.heart": "One half of the heart of the necropolis ({halves} of {total})",
    "book.blank": (
        "The next pages are stained with mist.\nOnly one word can be read, at the bottom: deeper."
    ),
    "book.page.10": (
        "Anselmo Ruiz, watchman, 1851.\n"
        "Tonight I crossed the graveyard gate. The dead do not sleep: they walk in a line, "
        "as if someone were calling them from below.\n"
        "Tomorrow I follow the line."
    ),
    "book.page.20": (
        "Anselmo Ruiz.\n"
        "The line goes down to the crypts. The mist is thicker there, "
        "and the lantern weighs twice as much.\n"
        "I hear a bell that no one rings. I will look for it."
    ),
    "book.page.30": (
        "Tomás Ibarra, watchman, 1863.\n"
        "I found this book beside a dead lantern. Of Anselmo, not even his cap. "
        "I follow his steps.\n"
        "The deeper tombstones bear dates that have not come yet."
    ),
    "book.page.40": (
        "Tomás Ibarra.\n"
        "The keepers have no faces. They guard something that beats under the earth, slowly, "
        "like a sleeping heart. Each beat puts out a lamp in town.\n"
        "If there are lanterns below, they can be lit too."
    ),
    "book.page.50": (
        "Tomás Ibarra.\n"
        "I lit the great lantern in the square of the dead. For a while, they all fell silent.\n"
        "Light can be given back. But there are more lanterns, and they lie deeper."
    ),
    "book.page.60": (
        "Ramón Quiroga, watchman, 1878.\n"
        "The ones before me were not fools: they were few. I brought oil for three nights.\n"
        "Down here there are no nights. There is only one, long, and it never ends."
    ),
    "book.page.70": (
        "Ramón Quiroga.\n"
        "A robed baron spoke to me. The necropolis does not steal out of hunger, but out of fear. "
        "It dreads the day no one remembers it, and it kept the dawn so as not to die "
        "entirely.\n"
        "He said its heart is not whole."
    ),
    "book.page.80": (
        "Ramón Quiroga.\n"
        "It is true. The heart is split in two, and two Divinities guard the halves.\n"
        "Whoever joins them brings back the dawn. I will not make it. Someone will have to."
    ),
    "book.page.90": (
        "Ramón Quiroga.\n"
        "My oil is running out. I leave the book where I found it, open.\n"
        "To whoever comes next: do not put out the lantern to rest. That is when they come."
    ),
    "book.page.100": (
        "Unsigned.\n"
        "If you read this, you are the last. We who came before did not return, "
        "but the light we left is still here: take it.\n"
        "What comes next is no keeper. It is a king, and it knows your name."
    ),
    "blessing.title": "Blessing of the Lantern",
    "blessing.hint": "Pick one, it lasts the whole run: click, 1/2/3 or arrows + Enter",
    "blessing.card": "Blessing",
    "blessing.card_owned": "Blessing · you have it x{count}",
    "blessing.steady_flame.name": "The Flame Holds Still",
    "blessing.steady_flame.desc": "{percent}% less damage taken",
    "blessing.noon_glow.name": "Noon in Hand",
    "blessing.noon_glow.desc": "+{percent}% damage",
    "blessing.quick_hours.name": "Light Hours",
    "blessing.quick_hours.desc": "+{percent}% fire rate",
    "blessing.night_round.name": "The Night Round",
    "blessing.night_round.desc": "+{percent}% speed",
    "blessing.long_vigil.name": "Long Vigil",
    "blessing.long_vigil.desc": "Recover {value:.0f} health per second",
    "blessing.calling_light.name": "The Calling Light",
    "blessing.calling_light.desc": "+{percent}% radius to gather gems and coins",
    # Ending (level 1000): game/intro.py → FINALE
    "finale.1": (
        "Both halves of the heart beat together in your hands.\nThe necropolis falls silent."
    ),
    "finale.2": (
        "Through a crack in the sky comes a grey light, then a pink one.\nThe dawn returns."
    ),
    "finale.3": (
        "In the watch book, at last, a watchman writes a word no one had written before:\nreturned."
    ),
    "finale.4": (
        "But the mist does not forget.\n"
        "While one dead man still stands, the watchman keeps his round."
    ),
    "finale.credits": (
        "The Last Watchman\nMade with Python and Pygame\nThank you for keeping the watch"
    ),
}
