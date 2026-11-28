// Rebuild the transparent Minecraft textures from the editable five-ink workshop drawings.
const fs = require("node:fs/promises");
const path = require("node:path");
const sharp = require("sharp");

const source = path.join(__dirname, "workshop_vectors");
const output = path.join(__dirname, "../src/main/resources/assets/beatjapgun/textures/gui/workshop");

async function render(svg, file, inks) {
    const { data, info } = await sharp(Buffer.from(svg), { density: 108 }).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    // Keep antialiasing in alpha. Even crossing strokes use one of the five original inks.
    for (let i = 0; i < data.length; i += 4) {
        if (data[i + 3] === 0) continue;
        let best = inks[0], distance = Infinity;
        for (const rgb of inks) {
            const error = (data[i] - rgb[0]) ** 2 + (data[i + 1] - rgb[1]) ** 2 + (data[i + 2] - rgb[2]) ** 2;
            if (error < distance) {
                best = rgb;
                distance = error;
            }
        }
        data[i] = best[0];
        data[i + 1] = best[1];
        data[i + 2] = best[2];
    }
    await sharp(data, { raw: { width: info.width, height: info.height, channels: 4 } })
        .png({ compressionLevel: 9 }).toFile(file);
}

async function main() {
    await fs.mkdir(output, { recursive: true });
    for (const file of (await fs.readdir(source)).filter(name => name.endsWith(".svg")).sort()) {
        const name = path.basename(file, ".svg");
        const svg = await fs.readFile(path.join(source, file), "utf8");
        const inks = [...svg.matchAll(/stroke:\s*#([a-f\d]{6});/gi)].map(match => Buffer.from(match[1], "hex"));
        if (inks.length !== 5) throw new Error(`Expected five stroke colors in ${file}`);
        const variants = [{ suffix: "", image: svg }];
        for (const layer of ["optic", "extension"]) {
            const hidden = `id="${layer}" display="none"`;
            if (!svg.includes(hidden)) continue;
            variants.push(...variants.map(v => ({
                suffix: v.suffix + "_" + layer,
                image: v.image.replace(hidden, `id="${layer}"`)
            })));
        }
        for (const { suffix, image } of variants) await render(image, path.join(output, name + suffix + ".png"), inks);
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
