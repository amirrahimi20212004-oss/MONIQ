"""SS-PERCEPTION-001 X2a: frozen LVIS v1 <-> COCO taxonomy (docs/SS-PERCEPTION-001-X2a.md section 4).

Frozen 2026-11-11 from LVIS category *metadata only* (names, synsets, synonyms,
definitions). No archived claim had been matched against LVIS when it was written.

Three relations of an LVIS category c to a COCO class k:

EXACT     c is the category the official lvis-api `data/coco_to_synset.json`
          maps k to (lvis-dataset/lvis-api @ 7d7f07d, file SHA-256 below).
          Copied verbatim as the synset; resolved to an LVIS v1 name at load.
SUBTYPE   c is a kind of k, so naming it k is correct ("mug" -> cup).
          EXACT and SUBTYPE together are ACCEPT(k).
AMBIGUOUS naming c as k is neither clearly right nor clearly wrong:
          - c is a superclass of k or overlaps k's COCO usage ("table" for
            dining table, "monitor" for tv, "telephone" for cell phone);
          - c is a part, contents or worn item that usually shares k's box
            (garments for person, drinks for cup, soup for bowl).
          A claim whose IoU >= 0.5 match is AMBIGUOUS is never counted as a
          mislabel or as correct.

An LVIS category in no class's ACCEPT or AMBIGUOUS set is OUT-OF-VOCABULARY
(OOV): no COCO class names it, even approximately.

HOT DOG: its official synset frank.n.02 has no LVIS v1 category, so hot dog
claims are UNMAPPED (unresolvable); "sausage" is AMBIGUOUS for hot dog.

HOUSEHOLD_OOV is coco.NOT_IN_COCO (written in SS-003, before X2a) resolved to
LVIS v1 names. Entries with no LVIS v1 category are listed in UNMEASURABLE.
"""

from __future__ import annotations

from .errors import ScoringError

SOURCE = {
    "repository": "https://github.com/lvis-dataset/lvis-api",
    "commit": "7d7f07def11da91f8b2710ce352c62a78fd5a7ad",
    "file": "data/coco_to_synset.json",
    "sha256": "e6d4a9ae5c5af4f7ce1258f8a0d65b7409cab832955f1aaa8b21bf80b62f9b40",
    "licence": "BSD-2-Clause (lvis-api LICENSE)",
}

# Official map, verbatim (COCO name -> WordNet synset).
EXACT_SYNSET = {
    "person": "person.n.01", "bicycle": "bicycle.n.01", "car": "car.n.01", "motorcycle": "motorcycle.n.01",
    "airplane": "airplane.n.01", "bus": "bus.n.01", "train": "train.n.01", "truck": "truck.n.01",
    "boat": "boat.n.01", "traffic light": "traffic_light.n.01", "fire hydrant": "fireplug.n.01",
    "stop sign": "stop_sign.n.01", "parking meter": "parking_meter.n.01", "bench": "bench.n.01",
    "bird": "bird.n.01", "cat": "cat.n.01", "dog": "dog.n.01", "horse": "horse.n.01", "sheep": "sheep.n.01",
    "cow": "beef.n.01", "elephant": "elephant.n.01", "bear": "bear.n.01", "zebra": "zebra.n.01",
    "giraffe": "giraffe.n.01", "backpack": "backpack.n.01", "umbrella": "umbrella.n.01",
    "handbag": "bag.n.04", "tie": "necktie.n.01", "suitcase": "bag.n.06", "frisbee": "frisbee.n.01",
    "skis": "ski.n.01", "snowboard": "snowboard.n.01", "sports ball": "ball.n.06", "kite": "kite.n.03",
    "baseball bat": "baseball_bat.n.01", "baseball glove": "baseball_glove.n.01",
    "skateboard": "skateboard.n.01", "surfboard": "surfboard.n.01", "tennis racket": "tennis_racket.n.01",
    "bottle": "bottle.n.01", "wine glass": "wineglass.n.01", "cup": "cup.n.01", "fork": "fork.n.01",
    "knife": "knife.n.01", "spoon": "spoon.n.01", "bowl": "bowl.n.03", "banana": "banana.n.02",
    "apple": "apple.n.01", "sandwich": "sandwich.n.01", "orange": "orange.n.01", "broccoli": "broccoli.n.01",
    "carrot": "carrot.n.01", "hot dog": "frank.n.02", "pizza": "pizza.n.01", "donut": "doughnut.n.02",
    "cake": "cake.n.03", "chair": "chair.n.01", "couch": "sofa.n.01", "potted plant": "pot.n.04",
    "bed": "bed.n.01", "dining table": "dining_table.n.01", "toilet": "toilet.n.02",
    "tv": "television_receiver.n.01", "laptop": "laptop.n.01", "mouse": "mouse.n.04",
    "remote": "remote_control.n.01", "keyboard": "computer_keyboard.n.01",
    "cell phone": "cellular_telephone.n.01", "microwave": "microwave.n.02", "oven": "oven.n.01",
    "toaster": "toaster.n.02", "sink": "sink.n.01", "refrigerator": "electric_refrigerator.n.01",
    "book": "book.n.01", "clock": "clock.n.01", "vase": "vase.n.01", "scissors": "scissors.n.01",
    "teddy bear": "teddy.n.01", "hair drier": "hand_blower.n.01", "toothbrush": "toothbrush.n.01",
}
UNMAPPED = ("hot dog",)

# A kind of k: naming it k is correct.
SUBTYPE = {
    "car": ("cab_(taxi)", "police_cruiser", "race_car", "convertible_(automobile)", "jeep", "minivan",
            "limousine"),
    "motorcycle": ("dirt_bike",),
    "airplane": ("jet_plane", "fighter_jet", "seaplane"),
    "bus": ("school_bus",),
    "train": ("bullet_train",),
    "truck": ("pickup_truck", "trailer_truck", "tow_truck", "garbage_truck", "fire_engine"),
    "boat": ("canoe", "kayak", "yacht", "ferry", "cruise_ship", "cargo_ship", "passenger_ship", "houseboat",
             "river_boat", "dinghy", "gondola_(boat)", "barge"),
    "bench": ("pew_(church_bench)",),
    "bird": ("crow", "dove", "duck", "duckling", "eagle", "falcon", "flamingo", "goose", "gull", "heron",
             "hummingbird", "mallard", "ostrich", "owl", "parakeet", "parrot", "pelican", "penguin", "pigeon",
             "puffin", "seabird", "vulture", "cock", "chicken_(animal)"),
    "cat": ("kitten",),
    "dog": ("puppy", "bulldog", "dalmatian", "pug-dog", "shepherd_dog"),
    "horse": ("pony", "foal"),
    "sheep": ("lamb_(animal)", "ram_(animal)", "black_sheep"),
    "cow": ("bull", "calf"),
    "bear": ("polar_bear", "grizzly"),
    "handbag": ("clutch_bag", "shoulder_bag", "wristlet", "satchel"),
    "umbrella": ("parasol",),
    "tie": ("bow-tie", "bolo_tie"),
    "sports ball": ("baseball", "basketball", "beachball", "bowling_ball", "football_(American)",
                    "ping-pong_ball", "soccer_ball", "softball", "tennis_ball", "volleyball"),
    "bottle": ("beer_bottle", "wine_bottle", "water_bottle", "thermos_bottle"),
    "wine glass": ("flute_glass",),
    "cup": ("mug", "teacup", "Dixie_cup"),
    "knife": ("pocketknife", "steak_knife"),
    "spoon": ("soupspoon", "wooden_spoon"),
    "bowl": ("soup_bowl", "sugar_bowl"),
    "orange": ("mandarin_orange", "clementine"),
    "sandwich": ("hamburger",),
    "cake": ("birthday_cake", "wedding_cake", "chocolate_cake", "cupcake"),
    "chair": ("armchair", "folding_chair", "highchair", "rocking_chair", "deck_chair", "recliner",
              "electric_chair"),
    "couch": ("sofa_bed", "loveseat"),
    "bed": ("bunk_bed", "crib"),
    "dining table": ("kitchen_table",),
    "sink": ("kitchen_sink", "washbasin"),
    "book": ("hardback_book", "paperback_book", "Bible", "comic_book", "phonebook"),
    "clock": ("alarm_clock", "wall_clock"),
}

_GARMENTS = ("coat", "jacket", "dress", "bridal_gown", "suit_(clothing)", "dress_suit", "wet_suit", "jumpsuit",
             "coverall", "overalls_(clothing)", "robe", "bathrobe", "cloak", "cape", "poncho", "raincoat", "parka",
             "ski_parka", "trench_coat", "lab_coat", "kimono", "costume", "sportswear", "swimsuit", "pajamas",
             "nightshirt", "jersey", "shirt", "polo_shirt", "sweater", "sweatshirt", "cardigan", "blazer", "vest",
             "life_jacket", "bulletproof_vest", "armor", "chain_mail", "trousers", "jean", "short_pants",
             "sweat_pants", "skirt", "apron", "tux", "tank_top_(clothing)", "blouse", "turtleneck_(clothing)",
             "halter_top", "legging_(clothing)", "tights_(clothing)", "underwear", "kilt", "ballet_skirt",
             "fleece", "flannel", "shawl", "mascot")
_DRINKS = ("cappuccino", "cocoa_(beverage)", "chocolate_milk", "milkshake", "smoothie", "lemonade", "fruit_juice",
           "orange_juice", "milk", "pop_(soda)", "root_beer", "cider", "alcohol", "liquor", "martini", "vodka",
           "tequila", "soya_milk")
_BAGS = ("tote_bag", "briefcase", "duffel_bag", "shopping_bag", "grocery_bag", "plastic_bag", "pouch",
         "saddlebag")
_BOWL_FOODS = ("soup", "stew", "salad", "applesauce", "yogurt", "pudding", "gelatin", "mashed_potato",
               "coleslaw", "hummus", "salsa")
_SEAT_PARTS = ("cushion", "pillow")

# Superclass, overlapping COCO usage, or part / contents / worn item sharing k's box.
AMBIGUOUS = {
    "person": _GARMENTS,
    "bicycle": ("tricycle", "unicycle"),
    "car": ("ambulance", "motor_vehicle", "camper_(vehicle)", "golfcart", "pickup_truck"),
    "motorcycle": ("motor_scooter",),
    "train": ("railcar_(part_of_a_train)", "passenger_car_(part_of_a_train)", "freight_car", "cabin_car"),
    "truck": ("ambulance", "motor_vehicle", "camper_(vehicle)", "forklift", "tractor_(farm_equipment)",
              "bulldozer", "power_shovel"),
    "bus": ("motor_vehicle",),
    "boat": ("raft",),
    "stop sign": ("street_sign",),
    "cat": ("pet",),
    "dog": ("pet",),
    "horse": ("horse_buggy", "horse_carriage"),
    "bear": ("giant_panda", "cub_(animal)"),
    "backpack": _BAGS,
    "handbag": _BAGS,
    "suitcase": _BAGS + ("trunk",),
    "skis": ("water_ski",),
    "kite": ("parasail_(sports)",),
    "baseball glove": ("glove",),
    "tennis racket": ("racket",),
    "bottle": ("canteen",) + _DRINKS,
    "wine glass": ("glass_(drink_container)", "chalice") + _DRINKS,
    "cup": ("glass_(drink_container)", "shot_glass", "measuring_cup", "trophy_cup") + _DRINKS,
    "bowl": ("dish", "fishbowl") + _BOWL_FOODS,
    "hot dog": ("sausage",),
    "cake": ("pastry", "muffin", "brownie"),
    "chair": ("wheelchair", "chaise_longue", "stool", "step_stool", "footstool", "ottoman", "music_stool",
              "beanbag") + _SEAT_PARTS,
    "couch": ("chaise_longue", "futon") + _SEAT_PARTS,
    "potted plant": ("flower_arrangement", "window_box_(for_plants)", "Christmas_tree"),
    "bed": ("mattress", "futon", "sofa_bed", "bedspread", "blanket", "quilt", "headboard") + _SEAT_PARTS,
    "dining table": ("table", "coffee_table", "desk", "tablecloth"),
    "toilet": ("urinal", "cistern"),
    "tv": ("monitor_(computer_equipment) computer_monitor",),
    "remote": ("control",),
    "cell phone": ("telephone",),
    "microwave": ("toaster_oven",),
    "oven": ("stove", "toaster_oven", "cooker"),
    "toaster": ("toaster_oven",),
    "sink": ("faucet", "water_faucet"),
    "book": ("notebook", "diary", "magazine", "booklet", "binder"),
    "clock": ("clock_tower", "watch", "pocket_watch", "timer"),
    "vase": ("urn", "pottery", "flower_arrangement", "bouquet"),
    "scissors": ("shears", "clippers_(for_plants)"),
    "teddy bear": ("toy", "doll", "rag_doll", "puppet"),
}

# coco.NOT_IN_COCO -> LVIS v1 names (pre-specified list; resolution frozen here).
HOUSEHOLD_OOV = {
    "toilet roll (SS-002 recordings)": ("toilet_tissue",),
    "keys": ("key",),
    "wallet": ("wallet",),
    "glasses": ("spectacles", "sunglasses"),
    "medicine packaging": ("medicine",),
    "shoes": ("shoe", "boot", "sandal_(type_of_shoe)", "slipper_(footwear)", "flip-flop_(sandal)"),
    "coat": ("coat",),
    "pen": ("pen",),
    "plate": ("plate", "paper_plate", "salad_plate"),
}
UNMEASURABLE = ("door", "stairs", "charger / cable", "light switch")


class Taxonomy:
    """The frozen relations resolved against one LVIS category list."""

    def __init__(self, categories: list[dict], coco_names: list[str]) -> None:
        by_name = {c["name"]: c for c in categories}
        by_synset = {c["synset"]: c for c in categories}
        if set(coco_names) != set(EXACT_SYNSET):
            raise ScoringError("COCO class list differs from the official map")
        self.coco_names = list(coco_names)
        self.name_of = {c["id"]: c["name"] for c in categories}
        self.exact: dict[str, int] = {}
        for k, syn in EXACT_SYNSET.items():
            if k in UNMAPPED:
                if syn in by_synset:
                    raise ScoringError(f"{k}: expected no LVIS category for {syn}")
                continue
            if syn not in by_synset:
                raise ScoringError(f"{k}: synset {syn} not in LVIS")
            self.exact[k] = by_synset[syn]["id"]

        def ids(names) -> frozenset:
            missing = [n for n in names if n not in by_name]
            if missing:
                raise ScoringError(f"not LVIS v1 category names: {missing}")
            return frozenset(by_name[n]["id"] for n in names)

        self.accept = {k: ids(SUBTYPE.get(k, ())) | ({self.exact[k]} if k in self.exact else set())
                       for k in coco_names}
        self.ambiguous = {k: ids(AMBIGUOUS.get(k, ())) for k in coco_names}
        for k in coco_names:
            if self.accept[k] & self.ambiguous[k]:
                raise ScoringError(f"{k}: a category is both ACCEPT and AMBIGUOUS")
        owners: dict[int, list[str]] = {}
        for k in coco_names:
            for c in self.accept[k]:
                owners.setdefault(c, []).append(k)
        clash = {self.name_of[c]: v for c, v in owners.items() if len(v) > 1}
        if clash:
            raise ScoringError(f"categories ACCEPTed by more than one COCO class: {clash}")
        self.accept_owner = {c: v[0] for c, v in owners.items()}
        linked = set(owners)
        for k in coco_names:
            linked |= self.ambiguous[k]
        self.oov = frozenset(c["id"] for c in categories if c["id"] not in linked)
        self.household = {item: ids(names) for item, names in HOUSEHOLD_OOV.items()}
        for item, cs in self.household.items():   # no COCO class may name it correctly
            if cs & set(self.accept_owner):
                raise ScoringError(f"household item {item} is ACCEPTed by a COCO class")

    def relation(self, k: str, c: int) -> str:
        if c in self.accept[k]:
            return "accept"
        if c in self.ambiguous[k]:
            return "ambiguous"
        if c in self.accept_owner:
            return "other_coco"
        if c in self.oov:
            return "oov"
        return "other_related"   # AMBIGUOUS for some other COCO class only

    def summary(self) -> dict:
        return {
            "lvis_categories": len(self.name_of), "oov_categories": len(self.oov),
            "accept_categories": len(self.accept_owner),
            "ambiguous_links": sum(len(v) for v in self.ambiguous.values()),
            "unmapped_coco": list(UNMAPPED),
            "household_oov": {k: sorted(self.name_of[c] for c in v) for k, v in self.household.items()},
            "unmeasurable_household": list(UNMEASURABLE),
        }
