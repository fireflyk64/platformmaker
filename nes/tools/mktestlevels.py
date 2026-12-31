#!/usr/bin/env python3
"""The small made-up levels the tests run on: build/testlevels/TEST*.json, in the PC editor's format.
   TEST   one of each feature, in the order tools/t_feat.py walks through them
   TEST2  every creature, under water;  TEST3 the same in a castle"""
import json, os, sys
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "testlevels")
os.makedirs(out, exist_ok=True)
def section(W, H, T, O, M, K, bg, music):
    return dict(MUSIC=music, OBJECTS=O, CLASSIC_SCROLL=0.0, DAREDEVIL=0.0, TILES_BG={}, WIDTH=float(W), MODIFIERS=M, HEIGHT=float(H),
                BACKGROUND=bg, MARKERS=K, KEEP_POWERUP=0.0, RAIN=0.0, TILES=T, SNOW=0.0)

W, H = 160, 27
T = {}; O = {}; M = {}; K = {}
for x in range(W):
    if 64 <= x <= 70: continue
    T[f"{x},25"] = "1,4"; T[f"{x},26"] = "1,5"
O["2,23"] = "MARIO"
O["10,21"] = "QUESTION BLOCK"; M["10,21"] = "MUSHROOM"; O["12,21"] = "BRICK"; O["13,21"] = "BRICK"
O["22,21"] = "QUESTION BLOCK"; M["22,21"] = "FIRE FLOWER"; O["34,24"] = "GOOMBA"
for y, (a, b) in ((23, ("18,16", "19,16")), (24, ("18,17", "19,17"))): T[f"40,{y}"] = a; T[f"41,{y}"] = b
O["40,22"] = "PIRANHA PLANT"
O["52,21"] = "FIREBAR"; K["52,21"] = "CLOCKWISE"
O["63,24"] = "MOVING PLATFORM"; K["63,24"] = "RIGHT"
O["80,24"] = "SPRING"
O["90,22"] = "CHECKPOINT"
K["100,23"] = "DOOR"; M["100,23"] = "TEXT:D1,MAIN"
K["120,23"] = "DOOR"; M["120,23"] = "DESTINATION:D1"
O["140,14"] = "FLAGPOLE"
O["110,24"] = "KOOPA"; O["46,21"] = "QUESTION BLOCK"; M["46,21"] = "STAR"; O["48,21"] = "QUESTION BLOCK"; M["48,21"] = "BEANSTALK"
json.dump({"MAIN": section(W, H, T, O, M, K, "CLASSIC", "LAND")}, open(os.path.join(out, "TEST.json"), "w"))

W, H = 120, 27
T = {}; O = {}; M = {}; K = {}
for x in range(W): T[f"{x},25"] = "1,4"; T[f"{x},26"] = "1,5"
O["2,23"] = "MARIO"
names = ["CHEEP CHEEP", "BLOOPER", "HAMMER BRO", "BOWSER", "THWOMP", "BOO", "BULLET GENERATOR", "BOUNCE PODOBOO", "SPINY", "BUZZY BEETLE", "PARAGOOMBA",
         "PARAKOOPA", "RED PARAKOOPA", "RED KOOPA", "FALLING PLATFORM", "FIREBAR", "PIRANHA PLANT", "KOOPA", "GOOMBA", "MUSHROOM"]
x = 10
for n in names:
    O[f"{x},{24 if n not in ('THWOMP', 'BOO', 'BLOOPER', 'CHEEP CHEEP', 'RED PARAKOOPA') else 19}"] = n; x += 5
json.dump({"MAIN": section(W, H, T, O, M, K, "UNDERWATER", "SWIM")}, open(os.path.join(out, "TEST2.json"), "w"))
json.dump({"MAIN": section(W, H, T, O, M, K, "CASTLE", "CASTLE")}, open(os.path.join(out, "TEST3.json"), "w"))
