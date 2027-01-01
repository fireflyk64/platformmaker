// Graphics subset of tools/skin.ts for the browser.
const QUARTERS = ["tl", "tr", "bl", "br"];
function rowsOf(pic, w, h) {
    const rows = pic.map((r) => (typeof r === "string" ? [...r].map((ch) => (ch === "." || ch === " " ? 0 : Number(ch))) : [...r]));
    if (rows.length !== h || rows.some((r) => r.length !== w))
        throw new Error(`picture must be ${w} x ${h}, got ${rows[0]?.length ?? 0} x ${rows.length}`);
    if (rows.some((r) => r.some((v) => !(v >= 0 && v <= 3))))
        throw new Error("colour numbers are 0..3");
    return rows;
}
/** the 8x8 tile at (x0, y0) of a picture -> its 16 bytes of CHR */
function tileBytes(rows, x0, y0) {
    const out = new Uint8Array(16);
    for (let y = 0; y < 8; y++)
        for (let x = 0; x < 8; x++) {
            const v = rows[y0 + y][x0 + x];
            out[y] |= (v & 1) << (7 - x);
            out[8 + y] |= (v >> 1) << (7 - x);
        }
    return out;
}
export class Skin {
    constructor(rom, manifest) {
        if (rom.length !== manifest.rom.size)
            throw new Error("this skin.json is not this ROM's");
        this.rom = Uint8Array.from(rom);
        this.m = manifest;
    }
    put(at, data) { this.rom.set(data, at); }
    same(at, data) { return data.every((v, i) => this.rom[at + i] === v); }
    // ------------------------------------------------------------ colours
    /** sprite palette n (0 hero, 1 player 2, 2 and 3 creatures): three console colours ($00-$3F) */
    setSpritePalette(n, colours) {
        this.put(this.m.palettes.sprite + 4 * n + 1, colours.slice(0, 3));
        if (n < 2)
            this.setHeroColours(n, colours.slice(0, 2));
    }
    /** the first two colours of player 0 / 1, normally or while he has the fire power */
    setHeroColours(player, two, fire = false) {
        this.put(this.m.palettes.hero + 4 * player + (fire ? 2 : 0), two.slice(0, 2));
    }
    /** background palette n of a theme: 0 = the backdrop's (four colours, the first is the screen's ground colour),
     *  1..3 = the cells' (three colours) */
    setThemePalette(theme, n, colours) {
        const at = this.m.palettes.theme + 16 * this.theme(theme) + 4 * n;
        if (n === 0) {
            for (let k = 0; k < 4; k++)
                this.rom[at + 4 * k] = colours[0]; // (colour 0 is one colour for all four)
            this.put(at + 1, colours.slice(1, 4));
        }
        else
            this.put(at + 1, colours.slice(0, 3));
    }
    theme(t) {
        if (typeof t === "number")
            return t;
        const i = this.m.backdrops.findIndex((b) => b.name === t);
        if (i < 0)
            throw new Error("no theme " + t);
        return i;
    }
    // ------------------------------------------------------------ sprites
    spr(tile) { return this.m.sprites.offset + 16 * tile; }
    /** frame: STAND WALK1 WALK2 JUMP HURT DUCK.  big is 16 x 32, small 16 x 16; both players use them */
    setHero(frame, big, small) {
        const h = this.m.sprites.hero, f = h.frames.indexOf(frame);
        if (f < 0)
            throw new Error("no hero frame " + frame);
        const parts = [[big, h.big_first + 8 * f, 4], [small, h.small_first + 4 * f, 2]];
        for (const [pic, first, n] of parts) {
            if (!pic)
                continue;
            const rows = rowsOf(pic, 16, 8 * n);
            for (let i = 0; i < 2 * n; i++)
                this.put(this.spr(first + i), tileBytes(rows, 8 * (i % 2), 8 * (i >> 1)));
        }
    }
    table(group, key, i) { return this.m[group].tables[key] + i; }
    /** the 16x16 blocks of a creature's frame: [column, level above the ground, block number] */
    blocks(name) {
        const out = [];
        if (!(name in this.m.sprites.frames))
            throw new Error("no sprite frame " + name);
        for (let col = this.m.sprites.frames[name], c = 0; col !== 255; col = this.rom[this.table("sprites", "wide", col)], c++)
            for (let b = col, lv = 0; b !== 255; b = this.rom[this.table("sprites", "up", b)], lv++)
                out.push([c, lv, b]);
        return out;
    }
    spriteSize(name) {
        const b = this.blocks(name);
        return [16 * (1 + Math.max(...b.map((x) => x[0]))), 16 * (1 + Math.max(...b.map((x) => x[1])))];
    }
    /** a creature or item frame (skin.json sprites.frames), in the size spriteSize() gives; the picture stands on the
     *  bottom line.  Where the frame has no block (above a short column) the picture must be empty. */
    setSprite(name, pic, palette) {
        const [w, h] = this.spriteSize(name), rows = rowsOf(pic, w, h), sp = this.m.sprites;
        const blocks = this.blocks(name), blank = sp.creature_tiles[0], small = new Set(Object.values(sp.small));
        for (const [, , b] of blocks)
            for (const q of QUARTERS)
                this.rom[this.table("sprites", q, b)] = blank;
        const used = new Set([blank, ...small]); // the blank tile and the 8x8 sprites stay
        for (let b = 0; b < sp.count; b++)
            for (const q of QUARTERS)
                used.add(this.rom[this.table("sprites", q, b)]);
        for (const [c, lv, b] of blocks) {
            QUARTERS.forEach((q, k) => {
                const data = tileBytes(rows, 16 * c + 8 * (k % 2), h - 16 * (lv + 1) + 8 * (k >> 1));
                let t = sp.creature_tiles.find((t) => used.has(t) && !small.has(t) && this.same(this.spr(t), data));
                if (t === undefined) {
                    t = sp.creature_tiles.find((t) => !used.has(t));
                    if (t === undefined)
                        throw new Error("no sprite tile left for " + name);
                    this.put(this.spr(t), data);
                    used.add(t);
                }
                this.rom[this.table("sprites", q, b)] = t;
            });
            if (palette !== undefined)
                this.rom[this.table("sprites", "pal", b)] = palette;
        }
    }
    /** an 8x8 sprite: BALL SPARK HAMMER PLAT BRICKBIT COINSM CURSOR */
    setSmall(name, pic, palette) {
        const sp = this.m.sprites;
        this.put(this.spr(sp.small[name]), tileBytes(rowsOf(pic, 8, 8), 0, 0));
        if (palette !== undefined)
            this.rom[sp.small_pal + Object.keys(sp.small).indexOf(name)] = palette;
    }
    // ------------------------------------------------------------ cells, letters, backdrops
    bgOffsets(tile) {
        const c = this.m.cells;
        return tile < c.own_tiles ? [c.offset + 16 * tile] : c.shared_offsets.map((o) => o + 16 * (tile - c.own_tiles));
    }
    /** the 16x16 picture of a level cell (skin.json cells.names).  Cells that show the same picture now (the bricks
     *  with different things inside, say) change together.  palette: 1..3, or 0 for the backdrop's tones */
    setCell(name, pic, palette) {
        const c = this.m.cells, rows = rowsOf(pic, 16, 16);
        if (!(name in c.names))
            throw new Error("no cell " + name);
        const look = (i) => [...QUARTERS, "pal", "bd"].map((k) => this.rom[this.table("cells", k, i)]).join();
        const me = c.names[name], mine = look(me);
        const all = Array.from({ length: c.count }, (_, i) => i);
        const group = this.rom[this.table("cells", "bd", me)] === 0 ? all.filter((i) => look(i) === mine) : [me];
        for (const i of group) {
            for (const q of QUARTERS)
                this.rom[this.table("cells", q, i)] = 0;
            this.rom[this.table("cells", "bd", i)] = 0;
            if (palette !== undefined)
                this.rom[this.table("cells", "pal", i)] = palette;
        }
        const used = new Set([0]);
        for (const i of all)
            if (this.rom[this.table("cells", "bd", i)] === 0)
                for (const q of QUARTERS)
                    used.add(this.rom[this.table("cells", q, i)]);
        QUARTERS.forEach((q, k) => {
            const data = tileBytes(rows, 8 * (k % 2), 8 * (k >> 1));
            let t = [...used].sort((a, b) => a - b).find((t) => this.same(this.bgOffsets(t)[0], data));
            if (t === undefined) {
                t = Array.from({ length: c.tiles }, (_, i) => i).find((t) => !used.has(t));
                if (t === undefined)
                    throw new Error("no background tile left for " + name);
                for (const o of this.bgOffsets(t))
                    this.put(o, data);
                used.add(t);
            }
            for (const i of group)
                this.rom[this.table("cells", q, i)] = t;
        });
    }
    /** a letter of the status bar and menus (skin.json font.chars); 8x8, drawn with colour 3 */
    setGlyph(ch, pic) {
        const f = this.m.font, i = f.chars.indexOf(ch);
        if (i < 0)
            throw new Error("no letter " + ch);
        this.put(f.offset + 16 * i, tileBytes(rowsOf(pic, 8, 8), 0, 0));
    }
    /** the picture behind a theme's levels, in the size skin.json gives it (w x h cells of 16x16).  It may have at
     *  most 96 different 8x8 tiles and 256 different 16x16 pieces. */
    setBackdrop(theme, pic) {
        const b = this.m.backdrops[this.theme(theme)], W = b.w, H = b.h, rows = rowsOf(pic, 16 * W, 16 * H);
        const tiles = new Map(), pieces = new Map(), cells = [];
        for (let y = 0; y < H; y++)
            for (let x = 0; x < W; x++) {
                const p = [0, 1, 2, 3].map((k) => {
                    const data = tileBytes(rows, 16 * x + 8 * (k % 2), 16 * y + 8 * (k >> 1)), key = data.join();
                    if (!tiles.has(key))
                        tiles.set(key, [tiles.size, data]);
                    return tiles.get(key)[0];
                });
                if (!pieces.has(p.join()))
                    pieces.set(p.join(), [pieces.size, p]);
                cells.push(pieces.get(p.join())[0]);
            }
        if (tiles.size > b.tiles || pieces.size > 256)
            throw new Error(`backdrop has ${tiles.size} tiles (of ${b.tiles}) and ${pieces.size} pieces (of 256)`);
        for (const [i, data] of tiles.values())
            this.put(b.tiles_offset + 16 * i, data);
        for (const [i, p] of pieces.values())
            for (let q = 0; q < 4; q++)
                this.rom[b.offset + 256 * q + i] = b.first_tile + p[q];
        this.put(b.offset + 1024, cells);
    }
}
