from podcast.check import check

FILLER = "Le marché attend une décision importante et personne ne bouge vraiment. " * 12


def alerts(script, **kw):
    return " | ".join(check(script + "\nRÉMY : " + FILLER, **kw))


def test_clean_script_has_no_alert():
    assert check("VIVIENNE : Le CAC gagne un pour cent, porté par les banques.\nRÉMY : Oui. " + FILLER) == []


def test_counts_price_ranges_but_not_percentages():
    script = ("RÉMY : Entre quarante-trois et quarante-sept mille cinq cents dollars, c'est normal.\n"
              "RÉMY : De cinq dollars trente-cinq à cinq dollars cinquante-six pour le cuivre.\n"
              "RÉMY : L'inflation est attendue entre trois virgule deux et trois virgule trois pour cent.")
    assert "2 fourchettes" in alerts(script, allowed_ranges=1)
    assert "fourchettes" not in alerts(script, allowed_ranges=2)


def test_repeated_numbers_in_episode_and_since_yesterday():
    level = "RÉMY : Le plancher est à quarante-trois mille huit cents dollars.\n"
    assert "quarante trois mille huit cents" in alerts(level * 2)
    assert "plusieurs fois" not in alerts("RÉMY : En deux mille vingt-sept.\nVIVIENNE : Oui, en deux mille vingt-sept.")
    six = "".join(f"RÉMY : Il vaut {u} mille deux cent trente dollars.\n" for u in ("deux", "trois", "quatre", "cinq", "six", "sept"))
    assert "épisode précédent" in alerts(six, previous=six)
    assert "épisode précédent" not in alerts(level, previous=level)


def test_too_long_and_too_many_short_questions():
    assert "3 000 au maximum" in alerts("RÉMY : " + "mot " * 3001)
    assert "1 sur 5" in alerts("VIVIENNE : Son range ?\nRÉMY : Large.\nVIVIENNE : Et sur la semaine ?")
