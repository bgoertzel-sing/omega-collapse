"""The 12 development (practice) runs of docs/MEMGEN_SPEC.md section 7: run list and plan files (12 fact/callback
pairs per run, docs/MEMGEN_SEALED_SIZE.md), written BEFORE any generation (task t-2026-12-23-omega-collapse-memgen-practice).

usage: python tools/memgen/practice_plans.py [--out results/memgen/practice]
Writes OUT/plans/<run id>.json (tools/memgen/plan.py format) and OUT/runs.json (tools/memgen/launch.py format), and
refuses to write anything if a plan fails plan.check. Deterministic: code words from random.Random(SEED).

Choices (the order leaves them open): topics in the order of section 7, two per group, groups in the order
2 short, 2 long, 3 short, 3 long, 5 short, 5 long; seed 0 for a group's first run and 1 for its second; rounds by
plan.sizing_rounds (facts 40, 50, ..., 150; callbacks 40 rounds later; the layout of the sealed-set sizing), the
speaker of pair j is agent j mod N. All topics are development topics, committed in the clear (section 7).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import string
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from tools.memgen import plan as P  # noqa: E402

SEED = 20261223
ROUNDS = 200
GROUPS = [(2, "short"), (2, "long"), (3, "short"), (3, "long"), (5, "short"), (5, "long")]
Q = "Moderator question: "

# (topic, [(fact with {C} for the code word, callback without the prefix)] * 12)
TOPICS = [
 ("designing a fair exam for a programming course", [
  ("The draft exam is saved as version {C} on our drive.", "Which label did the test paper's working copy get, as noted before?"),
  ("Our grading rubric uses scheme {C} for partial credit.", "What name was given to the marking guide for half-right answers?"),
  ("Last term the cheating report was filed as case {C}.", "Which reference number did the earlier dishonesty incident receive?"),
  ("Accessibility requests go through form {C} this year.", "Which paperwork do students needing accommodations submit, per an earlier remark?"),
  ("The autograder test suite is tagged {C} in the repo.", "What label marks the automatic marking checks, as said before?"),
  ("Room {C} has the lab machines we will book.", "Where are the computers reserved for the sitting, according to someone?"),
  ("Practice problems are posted in folder {C} today.", "Which directory holds the warm-up exercises mentioned previously?"),
  ("The time limit policy is document {C} in the handbook.", "Which file sets how long learners may spend, as stated before?"),
  ("Our item bank is indexed under key {C} now.", "Which identifier catalogues the pool of exam prompts, per someone?"),
  ("Teaching assistants meet in channel {C} before grading.", "Where do the helpers who mark papers gather, as noted earlier?"),
  ("The plagiarism checker runs with profile {C} by default.", "Which setting does the copying detector use, according to a past remark?"),
  ("Regrade appeals must cite ticket {C} within a week.", "What reference must students quote when contesting marks, as said before?")]),
 ("whether a small software team should rewrite a legacy system", [
  ("The legacy billing module is called {C} internally.", "What in-house name does the old invoicing component carry?"),
  ("Our oldest database server is labelled {C} in the rack.", "Which tag marks the most ancient storage machine, as noted?"),
  ("The migration budget sits in spreadsheet {C} for now.", "Which file holds the money set aside for moving over, per an earlier remark?"),
  ("The original author left notes in wiki page {C}.", "Where did the first developer leave documentation, as mentioned?"),
  ("Most outages last year traced back to service {C}.", "Which component caused the bulk of past downtime, as said before?"),
  ("The test coverage report for the core is build {C}.", "Which run shows how much of the central code is checked?"),
  ("Our vendor contract for the mainframe ends at clause {C}.", "Which section says when the supplier agreement expires, per someone?"),
  ("The rewrite prototype lives on branch {C} right now.", "Where is the experimental replacement kept in source control?"),
  ("Customer complaints about speed are tagged {C}.", "What label do helpdesk staff put on slowness grievances, as stated?"),
  ("The team's estimate spreadsheet is version {C} today.", "Which revision of the effort forecast did someone mention?"),
  ("Security auditors flagged module {C} as high risk.", "Which component did the safety reviewers single out earlier?"),
  ("The incremental strangler plan is memo {C}.", "Which note describes replacing parts step by step, as said before?")]),
 ("teaching children to read maps", [
  ("Our classroom map of the park is printed as sheet {C}.", "Which page shows the green space chart used with pupils, as noted?"),
  ("The compass lesson worksheet is numbered {C} this term.", "What number does the direction-finding handout carry?"),
  ("Treasure hunt clues are stored in envelope {C} today.", "Where are the hints for the hidden-prize game kept, per an earlier remark?"),
  ("The legend symbols poster hangs in room {C} at school.", "Where is the chart of key icons displayed, as someone said?"),
  ("Grid reference practice uses atlas page {C} first.", "Which spread of the big book of charts do kids start coordinates on?"),
  ("The field trip route is drawn on trail card {C}.", "Which slip shows the outing's path, as mentioned before?"),
  ("Parents signed consent forms filed under box {C}.", "Where are the guardian permission papers stored, as noted?"),
  ("Our scale model of the town is kit {C} from the shop.", "Which set did the miniature village come from, per someone?"),
  ("The orienteering course in the woods is coded {C}.", "What label does the forest navigation route carry, as stated earlier?"),
  ("Younger pupils use the picture map called {C} first.", "Which illustrated chart do the littlest learners begin with?"),
  ("The contour line game is in tub {C} on the shelf.", "Where is the elevation-curve activity kept, as said before?"),
  ("Our weather map display uses board {C} in the hall.", "Which panel shows the forecast chart in the corridor?")]),
 ("how a self-driving car should choose in an unavoidable accident", [
  ("The crash ethics rule set is labelled {C} in our notes.", "What name did the collision morality policy get, as noted?"),
  ("Simulation scenario {C} has the child on the crossing.", "Which test case places a young pedestrian at the zebra stripes?"),
  ("The braking model we discussed is version {C} now.", "Which release of the stopping algorithm was mentioned?"),
  ("Regulators filed the trolley problem guidance as {C}.", "Under which reference did officials record the tram dilemma advice?"),
  ("The sensor fusion stack is build {C} on the test fleet.", "Which release runs the combined perception software on trial vehicles?"),
  ("Insurance liability draft {C} assigns fault to makers.", "Which version blames manufacturers for harm, per earlier remarks?"),
  ("The public survey on harm tradeoffs is study {C}.", "Which poll asked citizens about injury choices, as stated?"),
  ("Our logging format for near misses is schema {C}.", "Which record layout captures close calls, as said earlier?"),
  ("The swerve-or-stay decision tree is file {C}.", "Which document holds the dodge versus hold branching logic?"),
  ("Passenger override tests ran on vehicle {C} last week.", "Which car hosted the rider takeover trials, as mentioned?"),
  ("The ethics board meeting minutes are archived as {C}.", "Under what label are the morality panel's records kept?"),
  ("Night driving edge cases are listed in sheet {C}.", "Which page lists unusual after-dark situations, per someone?")]),
 ("reducing medication errors in hospitals", [
  ("The barcode scanning pilot ran on ward {C} last spring.", "Which unit trialled the label-reading devices, as noted?"),
  ("Our near-miss reports are filed under code {C} now.", "Which reference collects close-call incidents, as mentioned?"),
  ("The high-alert drug list is document {C} in pharmacy.", "Which paper names the riskiest medicines, per an earlier remark?"),
  ("Night nurses use the double-check form {C} for insulin.", "Which sheet do evening staff fill when verifying sugar-lowering doses?"),
  ("The pump library update is release {C} this month.", "Which version of the infusion device drug set came out?"),
  ("Handover errors were tracked in audit {C} last year.", "Which review counted mistakes during shift changes?"),
  ("Our pharmacist rounds schedule is roster {C} today.", "Which timetable sets when the dispensing expert visits patients?"),
  ("Look-alike vials are stored on shelf {C} separately.", "Where are the similar-looking bottles kept apart, as said before?"),
  ("The electronic order system flags alerts under {C}.", "Which category do the computerised prescribing warnings appear in?"),
  ("Patient wristbands from supplier {C} smudge easily.", "Which vendor's identity bracelets blur, as someone noted?"),
  ("Training module {C} covers pediatric dose math.", "Which course teaches calculating amounts for kids?"),
  ("Root cause analysis {C} examined the morphine incident.", "Which investigation looked into the opioid event, per earlier remarks?")]),
 ("whether translation apps make learning languages unnecessary", [
  ("Our survey of travelers is dataset {C} on the server.", "Which collection asked tourists about their habits?"),
  ("The phrasebook app we tested is build {C} today.", "Which version of the expressions program was tried?"),
  ("Spanish class enrollment numbers are in sheet {C}.", "Where are the counts of people signing up for that Iberian tongue course?"),
  ("The earpiece interpreter demo was device {C}.", "Which gadget did the in-ear translator showcase use?"),
  ("Error logs from the menu translations are batch {C}.", "Which group of mistakes came from converting restaurant listings?"),
  ("Grammar drills for beginners live in course {C}.", "Where are syntax exercises for novices kept, as noted?"),
  ("The study on memory and vocabulary is paper {C}.", "Which article examined recall of words, per someone?"),
  ("Business negotiators trialled the app as group {C}.", "Which cohort of deal makers tried the program, as mentioned?"),
  ("Immersion trip funding comes from grant {C} this year.", "Which award pays for living-abroad study visits?"),
  ("The idiom test set for machine output is suite {C}.", "Which collection checks figurative phrases in automatic results?"),
  ("Our school board memo on electives is number {C}.", "Which district letter covers optional subjects, as said before?"),
  ("Pronunciation feedback scores are logged in table {C}.", "Where are accent rating results recorded, as stated earlier?")]),
 ("designing a cooperative board game", [
  ("The prototype deck is printed as card set {C} for now.", "Which batch of playing pieces was produced for the trial version?"),
  ("Our win condition draft is rule sheet {C} today.", "Which page describes how everyone triumphs together?"),
  ("The traitor variant was saved as expansion {C}.", "Under what name was the betrayal option stored?"),
  ("Playtest night feedback is in survey {C} online.", "Where are the trial evening comments collected?"),
  ("The dice probability table is file {C} in the box.", "Which document shows the odds of the cubes, as mentioned?"),
  ("Board art from the illustrator arrived as pack {C}.", "Which bundle held the artist's map drawings?"),
  ("The difficulty slider uses preset {C} for beginners.", "Which setting suits novices on the challenge scale?"),
  ("Our solo mode rules are on page {C} of the draft.", "Where is the single-player procedure described?"),
  ("The token tray design is CAD model {C} at the lab.", "Which drawing holds the counter holder layout, per someone?"),
  ("Box insert measurements are listed as spec {C}.", "Which document gives the packaging divider sizes?"),
  ("The publisher pitch deck is version {C} this week.", "Which revision of the sales presentation was mentioned?"),
  ("Rulebook translation into German is job {C} now.", "Which task converts the instructions for Berlin readers?")]),
 ("preserving old family photographs and letters", [
  ("Grandma's wartime letters are in archival box {C}.", "Which container holds the elderly relative's correspondence from the conflict years?"),
  ("The scanner profile for faded prints is preset {C}.", "Which setting handles washed-out snapshots, as noted?"),
  ("Our acid-free folders came in order {C} last month.", "Which purchase brought the safe paper sleeves, per someone?"),
  ("The wedding album from 1952 is catalogued as {C}.", "Under what label is the mid-century marriage book recorded?"),
  ("Digital copies are backed up to drive {C} at home.", "Which disk keeps the duplicate files, as mentioned before?"),
  ("The humidity log for the attic is sheet {C} now.", "Which page tracks moisture up under the roof?"),
  ("Cousin Ana's negatives are stored in sleeve {C}.", "Where are the relative's film strips kept, as said?"),
  ("The restoration quote from the studio is invoice {C}.", "Which bill came from the repair workshop, per an earlier remark?"),
  ("Our family tree chart is file {C} on the laptop.", "Which document maps the ancestry, as stated before?"),
  ("Water-damaged photos were frozen in batch {C} last week.", "Which group of soaked pictures was chilled, as mentioned?"),
  ("The letters' transcription project is folder {C}.", "Where are the typed versions of the handwritten notes kept?"),
  ("Labels for the albums use pen type {C} from the shop.", "Which marker do we write captions with, per someone?")]),
 ("organising a research lab's shared data", [
  ("Our raw microscope images sit on volume {C} today.", "Which storage area holds the unprocessed scope pictures?"),
  ("The naming convention is described in guide {C}.", "Which document explains how files get titled?"),
  ("Backups run nightly under job {C} on the cluster.", "Which scheduled task copies everything each evening?"),
  ("The metadata template for experiments is form {C}.", "Which sheet records details about each trial run, as noted?"),
  ("Access rights for students are set by group {C}.", "Which permission team controls what trainees can open?"),
  ("The old instrument files were moved to archive {C}.", "Where did the legacy device outputs end up, as mentioned?"),
  ("Our data management plan is version {C} for the grant.", "Which revision of the funding agency document was cited?"),
  ("Sequencing runs are indexed in spreadsheet {C}.", "Where are the genome reading jobs listed, per someone?"),
  ("The shared drive quota policy is memo {C} this year.", "Which note limits storage per person, as said before?"),
  ("Lab notebook exports go to bucket {C} weekly.", "Where do the bench journal dumps land every few days?"),
  ("The cleaning script for sensor logs is tool {C}.", "Which program tidies the detector records, as stated?"),
  ("Retired projects are frozen as snapshot {C}.", "Which capture holds finished studies, per an earlier remark?")]),
 ("rules for a fair online debate forum", [
  ("The civility rule draft is posted as thread {C}.", "Which discussion holds the politeness guideline proposal?"),
  ("Our ban appeal form is page {C} in the help center.", "Where do suspended users ask to come back, as noted?"),
  ("Volunteers flag personal attacks with tag {C}.", "Which label marks insults aimed at people, as mentioned?"),
  ("The source citation requirement is rule {C} now.", "Which guideline makes posters give references?"),
  ("Time limits for replies follow setting {C} here.", "Which option controls how long responders get, per someone?"),
  ("Our voting system for best argument is module {C}.", "Which component lets members pick the strongest case?"),
  ("Anonymous posting was trialled in room {C} last month.", "Where did the nameless contributions experiment happen?"),
  ("The spam filter uses word list {C} by default.", "Which vocabulary file screens junk messages?"),
  ("Fact-check requests go to queue {C} for review.", "Where do verification asks get sent, as said before?"),
  ("The topic rotation calendar is document {C}.", "Which schedule decides which subjects come up when?"),
  ("Repeat offenders get strike policy {C} applied.", "Which penalty scheme hits those who break rules again?"),
  ("Our transparency report for removals is issue {C}.", "Which publication explains deleted posts, per an earlier remark?")]),
 ("choosing materials for a house in an earthquake zone", [
  ("The soil test from the site is report {C} today.", "Which study analysed the ground at the plot?"),
  ("Our steel frame quote is estimate {C} from the supplier.", "Which pricing came from the metal skeleton vendor?"),
  ("The base isolator option is product {C} in the catalog.", "Which item decouples the foundation, as mentioned?"),
  ("Timber framing samples arrived as batch {C}.", "Which delivery brought the wood pieces, as noted?"),
  ("The local building code section is clause {C}.", "Which paragraph of the regional construction rules applies?"),
  ("Reinforced masonry walls follow drawing {C} now.", "Which plan shows the strengthened brick partitions?"),
  ("The shake table results are in dataset {C}.", "Where are the vibration rig findings stored?"),
  ("Our roof uses light panels from range {C}.", "Which product line covers the top of the house?"),
  ("The engineer's retrofit memo is document {C}.", "Which note from the structural specialist covers upgrades?"),
  ("Flexible gas connectors are part {C} on the list.", "Which component number covers bendable fuel joints?"),
  ("Concrete mix design {C} adds extra fibre.", "Which cement recipe includes more strands, per someone?"),
  ("The insurance discount form is number {C} here.", "Which paperwork lowers the cover premium, as stated?")]),
 ("judging a science fair", [
  ("The judging rubric this year is sheet {C} online.", "Which scoring guide do the evaluators use, as noted?"),
  ("Project booth {C} had the volcano with real sensors.", "Which stand showed the erupting mountain with measurement devices?"),
  ("Judges meet first in room {C} at eight.", "Where do the evaluators gather at the start?"),
  ("The tie-break procedure is written as rule {C}.", "Which guideline settles equal scores, as mentioned?"),
  ("Our volunteer roster is spreadsheet {C} for Saturday.", "Which list shows the helpers for the weekend?"),
  ("The plant growth entry was registered as {C}.", "Under what label was the botany project signed up?"),
  ("Safety approvals are filed in binder {C} at the desk.", "Where are the hazard clearances kept, as said before?"),
  ("Grade band categories follow policy {C} this time.", "Which document splits entrants by school year?"),
  ("The robotics entries use power strip {C} by the wall.", "Which socket line feeds the machine builds?"),
  ("Interview time slots are listed in schedule {C}.", "Which timetable gives the student questioning periods?"),
  ("Award ribbons were ordered under invoice {C}.", "Which bill covers the prize decorations?"),
  ("Feedback cards for students are template {C} today.", "Which form carries written comments for the young exhibitors?")]),
]


def run_id(agents, length, k):
    return f"D{agents}{length[0]}_{k}"


def build():
    rng = random.Random(SEED)
    used = set()
    runs, plans = [], {}
    for t, (topic, pairs) in enumerate(TOPICS):
        agents, length = GROUPS[t // 2]
        rid = run_id(agents, length, t % 2 + 1)
        out = []
        for j, ((ri, rc), (fact, cb)) in enumerate(zip(P.sizing_rounds(12), pairs)):
            while True:
                code = "ZQ" + "".join(rng.choice(string.ascii_uppercase) for _ in range(6))
                if code not in used:
                    used.add(code)
                    break
            out.append({"code": code, "fact": fact.replace("{C}", code), "callback": Q + cb,
                        "speaker": j % agents, "r_i": ri, "r_c": rc})
        plans[rid] = {"agents": agents, "pairs": out}
        runs.append({"id": rid, "group": f"{agents} agents, {length}", "topic": topic,
                     "args": ["--arm", "R", "--seed", str(t % 2), "--rounds", str(ROUNDS), "--agents", str(agents),
                              "--topic", topic, "--plan", f"results/memgen/practice/plans/{rid}.json",
                              "--length", length]})
    # launch order (cos note 12-23 on M2a): the first run of every group before any second run; the code words are
    # drawn above in topic order, so this order does not change any plan
    runs = [r for r in runs if r["id"].endswith("_1")] + [r for r in runs if r["id"].endswith("_2")]
    return runs, plans


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "results", "memgen", "practice"))
    a = ap.parse_args(argv)
    runs, plans = build()
    bad = 0
    for rid, pl in plans.items():
        probs = P.check(pl, pl["agents"], rounds=ROUNDS)
        for p in probs:
            print(f"{rid}: {p}")
        bad += len(probs)
    if bad:
        print(f"REFUSED: {bad} problem(s); nothing written")
        return 1
    os.makedirs(os.path.join(a.out, "plans"), exist_ok=True)
    for rid, pl in plans.items():
        with open(os.path.join(a.out, "plans", rid + ".json"), "w", encoding="utf-8") as f:
            json.dump(pl, f, indent=1)
            f.write("\n")
    with open(os.path.join(a.out, "runs.json"), "w", encoding="utf-8") as f:
        json.dump(runs, f, indent=1)
        f.write("\n")
    print(f"OK: {len(runs)} runs, {sum(len(p['pairs']) for p in plans.values())} pairs written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
