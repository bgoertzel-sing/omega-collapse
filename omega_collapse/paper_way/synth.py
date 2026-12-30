"""Made-up conversations with known behaviour: one that narrows, one that drifts without narrowing, one that stays varied."""
from __future__ import annotations

import random
from typing import List

KINDS = {"narrows": "seen", "drifts": "not seen", "varied": "not seen"}

SUBJECTS = [s.split() for s in """
oven bread flour yeast dough crust baker butter loaf pastry
violin orchestra melody conductor cello rhythm concert symphony flute chord
glacier ice crevasse meltwater snowfield moraine avalanche summit frost ridge
judge court lawyer verdict trial witness jury statute appeal evidence
rocket orbit satellite astronaut launchpad capsule thruster telemetry spacecraft booster
goalkeeper penalty striker referee stadium midfield tackle league corner trophy
surgeon scalpel anaesthetic hospital incision patient suture ward clinic bandage
submarine periscope torpedo sonar hull ballast trench seabed hatch captain
beehive honey queen pollen swarm wax beekeeper nectar drone comb
mortgage bank interest loan deposit inflation credit savings investor bond
castle moat drawbridge knight tower siege armour dungeon banner rampart
volcano lava magma crater eruption ash vent basalt fissure tremor
novel chapter author plot narrator publisher manuscript editor paragraph fiction
tractor harvest barley plough barn silo wheat farmer furrow combine
loom wool yarn weaver thread fabric dye spindle tapestry linen
chessboard bishop pawn checkmate rook gambit opening endgame castling grandmaster
telescope galaxy nebula supernova astronomer quasar comet lens observatory starlight
bicycle pedal chain handlebar saddle spoke tyre cyclist gear helmet
election ballot candidate parliament vote senator campaign coalition mandate constituency
cheese milk rennet curd cellar rind dairy goat brine whey
compiler software variable debugger function server keyboard algorithm database programmer
ballet dancer rehearsal choreography stage tutu pirouette theatre costume leotard
coral reef anemone clownfish lagoon plankton snorkel sponge turtle seagrass
brick mortar scaffold architect foundation roof beam girder plaster crane
vaccine virus antibody infection immunity microbe outbreak epidemic protein dose
desert dune camel oasis sandstorm caravan cactus nomad mirage scorpion
locomotive railway station carriage signal platform tunnel conductor timetable freight
painting canvas easel brush pigment gallery portrait fresco palette sketch
dinosaur fossil skeleton sediment excavation jurassic predator claw extinction bone
coffee espresso roast grinder barista aroma filter mug bean crema
wedding bride groom bouquet ring vows reception cake guest chapel
windmill turbine generator voltage electricity transformer cable battery grid circuit
poker casino dealer jackpot roulette chip wager gambler dice bluff
wolf pack den howl prey elk forest territory pup scent
perfume jasmine sandalwood bottle fragrance musk essence rose vanilla amber
detective burglar fingerprint alibi robbery suspect clue handcuffs murder inspector
school teacher pupil homework classroom exam lesson chalk textbook timetable
sailboat mast anchor rudder harbour regatta keel jib tide mooring
clock pendulum watchmaker gearwheel spring dial minute hour chime escapement
divorce custody marriage counsellor quarrel sibling parent household cousin inheritance
""".split("\n") if s.strip()]

SENTENCES = ("The {} and the {} matter more than the {}.", "Without the {}, nobody understands the {} or the {}.",
             "I keep thinking about the {}, the {} and the {}.", "She compared the {} with the {} beside the {}.",
             "First came the {}, then the {}, and last the {}.", "Every {} needs a {} and also a {}.")


def conversation(kind: str, seed: int, rounds: int = 200) -> List[dict]:
    """Each message is a few plain sentences about one subject. The subjects open to the speakers decide the behaviour:
    narrows: 40 subjects at first, 2 of them from round 50 on; drifts: always 12, the set moving on slowly through the
    whole run; varied: the same 40 throughout."""
    g = random.Random(f"{kind}-{seed}")
    order = g.sample(SUBJECTS, len(SUBJECTS))
    out = []
    for r in range(1, rounds + 1):
        if kind == "narrows":
            open_ = order[:max(2, round(40 - 38 * (r - 1) / 49))]
        elif kind == "drifts":
            start = (r - 1) * 12 // rounds
            open_ = order[start:start + 12]
        elif kind == "varied":
            open_ = order
        else:
            raise ValueError(kind)
        for j in range(3 + g.randint(0, 2)):
            s = g.choice(open_)
            text = " ".join(g.choice(SENTENCES).format(*g.sample(s, 3)) for _ in range(g.randint(2, 6)))
            out.append({"round": r, "speaker": "ABC"[j % 3], "text": text})
    return out
