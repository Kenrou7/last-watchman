"""Casos borde de la recompensa de habilidad y de los espacios: sin habilidades,
índices fuera de rango, colas de varias recompensas y selección con teclado."""

import random

import pytest

from game.i18n import t
from game.skills.reward import LEARN, UPGRADE, OfferKind, SkillReward
from game.skills.slots import Skill, SkillSlots


def empty_reward(**kwargs: int) -> SkillReward:
    return SkillReward(random.Random(0), SkillSlots(), **kwargs)


def test_boss_reward_without_skill_defs_clears_the_queue():
    r = SkillReward(random.Random(0), SkillSlots(defs={}))
    r.queue()
    r.queue()
    r.next_offer()
    assert not r.choosing and r.pending == 0


def test_level_offer_without_owned_skills_clears_the_queue():
    r = empty_reward()
    r.level_ups = 2
    r.next_level_offer()
    assert not r.choosing and r.level_ups == 0


def test_no_offer_without_pending_rewards():
    r = empty_reward()
    r.next_offer()
    r.next_level_offer()
    assert not r.choosing


def test_an_open_offer_is_not_replaced():
    r = empty_reward()
    r.skills.learn("coil")
    r.queue()
    r.next_offer()
    shown = r.offer
    r.level_ups = 1
    r.next_level_offer()
    r.queue()
    r.next_offer()
    assert r.offer is shown and r.kind is OfferKind.BOSS


def test_choose_without_offer_fails_loudly():
    with pytest.raises(RuntimeError):
        empty_reward().choose(0)


@pytest.mark.parametrize("index", [-1, 99])
def test_choose_out_of_range_keeps_the_offer(index: int):
    r = empty_reward()
    r.queue()
    r.next_offer()
    offer = r.offer
    r.choose(index)
    assert r.offer == offer and r.pending == 1 and r.skills.owned == []


def test_queued_boss_rewards_show_one_after_another():
    r = empty_reward(choices=1)
    r.queue()
    r.queue()
    r.next_offer()
    r.choose(0)
    assert r.choosing and r.kind is OfferKind.BOSS and r.pending == 1
    r.choose(0)
    assert not r.choosing and r.pending == 0 and len(r.skills.owned) >= 1


def test_queued_level_ups_show_one_after_another():
    r = empty_reward()
    r.skills.learn("coil")
    r.level_ups = 2
    r.next_level_offer()
    r.choose(0)
    assert r.choosing and r.kind is OfferKind.LEVEL
    r.choose(0)
    assert not r.choosing and r.skills.levels == {"coil": 3}


def test_boss_offer_never_exceeds_the_pool():
    r = empty_reward(choices=10)
    r.queue()
    r.next_offer()
    assert r.offer is not None and sorted(r.offer) == sorted(r.boss_pool())


def test_selection_wraps_around_and_resets_on_new_offer():
    r = empty_reward()
    r.skills.learn("coil")
    r.skills.learn("bell")
    r.level_ups = 2
    r.next_level_offer()
    r.move_selection(-1)
    assert r.selected == 1
    r.move_selection(1)
    assert r.selected == 0
    r.select(1)
    r.choose(1)
    assert r.selected == 0


def test_move_selection_without_offer_does_nothing():
    r = empty_reward()
    r.move_selection(1)
    assert r.selected == 0


def test_learn_card_says_it_is_new():
    r = empty_reward()
    card = r.card(LEARN + "mortar")
    assert card.title == t("skill.mortar.name") and card.level == "Habilidad nueva"


def test_upgrade_card_of_unowned_skill_fails():
    with pytest.raises(KeyError):
        empty_reward().card(UPGRADE + "coil")


def test_skill_level_below_one_is_rejected():
    with pytest.raises(ValueError):
        Skill("coil", level=0)
