package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.util.Mth;

import static dev.tides.client.WhaleMotion.ease;

/** A porcelain death mask on a cetacean. Its paired swimming blades become the
 * central wings, its folded mantle becomes the two outer pairs. Local +Z faces the player. */
final class WhaleModel extends WhaleMesh {
    WhaleModel(WhaleRenderer.Frame frame, PoseStack.Pose pose, VertexConsumer out) {
        super(frame, pose, out);
    }

    void draw() {
        if (m.abyss > .002F) eclipse();
        at(0, m.height, m.surge);
        yaw(m.twist);
        roll(m.bank);
        pitch(m.lean);
        body();
        if (m.abyss < .998F) spine();
        for (int s = -1; s <= 1; s += 2) {
            at(0, 0, 0);
            scale(s, 1, 1);
            shoulder(s);
            for (int i = -1; i <= 1; i++) wing(s, i);
            for (int i = 0; i < 3; i++) veil(s, i);
            end();
        }
        at(0, .14F, 1.68F);
        yaw(-m.twist * .55F);
        roll(-m.bank * .45F);
        pitch(-.33F * m.lean + 4);
        mask();
        end();
        end();
    }

    private void body() {
        shell(INK, DEEP, -2.93F, .03F, .04F, -2.65F, 1.1F, 1.12F);
        shell(DEEP, EDGE, -2.65F, 1.1F, 1.12F, -1.64F, 1.77F, 1.48F);
        shell(BLUE, MIST, -1.64F, 1.77F, 1.48F, -.28F, 2.05F, 1.72F);
        shell(LAPIS, SILK, -.28F, 2.05F, 1.72F, .72F, 1.98F, 1.59F);
        shell(DEEP, SILK, .72F, 1.98F, 1.59F, 1.38F, 1.52F, 1.29F);
        shell(INK, MIST, 1.38F, 1.52F, 1.29F, 1.74F, 1.03F, .97F);
        shell(INK, MIST, 1.74F, 1.03F, .97F, 1.8F, .02F, .02F);
        // The dorsal plating fans backwards. Each overlaps the following plate.
        for (int i = 0; i < 5; i++) {
            float taper = 1 - .052F * i * i / 2;
            at(0, 1.56F - .038F * i * i, .92F - .73F * i);
            pitch(-6 - 6 * i);
            for (int side = -1; side <= 1; side += 2) {
                at(0, 0, 0);
                scale(side * taper, 1, 1);
                roll(-15);
                spar(i % 2 == 0 ? BLUE : LAPIS, 1.46F, .25F, .6F, .19F, .33F);
                at(0, .23F, -.46F);
                spar(i == 0 || i == 3 ? GOLD : EDGE, 1.44F, .035F, .055F, .01F, .02F);
                end();
                end();
            }
            end();
        }
    }

    private void shoulder(int s) {
        // Underside grooves continue from the mask down to the keel.
        for (int i = 0; i < 4; i++) {
            at(.15F + i * .29F, -.59F, 1.63F - .06F * i);
            pitch(29);
            roll(-93 - i * 5);
            spar(i % 2 == 0 ? MIST : SILK, 1.22F - i * .071F, .103F, .12F, .068F, .05F);
            end();
        }
        for (int i = 0; i < 4; i++) {
            at(1.02F, .97F - .23F * i, 1.13F - .73F * i);
            yaw(24);
            roll(-28 + i * 5 + 4 * m.beat + 11 * m.flare);
            spar(i % 2 == 0 ? LAPIS : BLUE, 1.48F, .36F, .58F, .13F, .41F);
            at(0, .34F, .44F);
            roll(-7);
            spar(i == 0 ? GOLD : EDGE, 1.54F, .052F, .09F, .012F, .029F);
            end();
            end();
        }
        // Large gold hinge shared between a blade and its two mantle plates.
        at(1.73F, .39F, 1.18F);
        yaw(37);
        roll(s * 3 + m.beat * 4);
        gem(BRASS, GOLD, .45F, .64F, .27F);
        at(0, 0, .14F);
        gem(RIM, GOLD, .36F, .51F, .19F);
        at(0, 0, .115F);
        gem(m.flare > .25F ? LIGHT : AQUA, SURF, .19F, .34F, .14F);
        end();
        end();
        end();
    }

    // Each row is height, half-width and depth at the ridge. The cheek planes
    // fold away from the ridge, leaving room for a separate inlaid eye socket.
    private static final float[][] MASK = {
            {-1.27F, .075F, .61F}, {-.62F, .50F, .72F}, {-.32F, .96F, .75F},
            {.17F, 1.20F, .77F}, {.68F, 1.15F, .69F}, {1.06F, .69F, .55F}, {1.13F, .02F, .51F}
    };

    private void mask() {
        for (int s = -1; s <= 1; s += 2) {
            at(0, 0, 0);
            scale(s, 1, 1);
            for (int i = 1; i < MASK.length; i++) {
                float[] a = MASK[i - 1], b = MASK[i];
                float x = a[1], y = b[1], za = a[2] - x * .24F, zb = b[2] - y * .24F;
                face(i < 2 ? MIST : i == 2 ? SILK : PEARL, p(0, a[0], a[2]), p(x, a[0], za),
                        p(y, b[0], zb), p(0, b[0], b[2]));
                face(i < 2 ? EDGE : MIST, p(x, a[0], za), p(x * 1.09F, a[0], za - .14F),
                        p(y * 1.09F, b[0], zb - .14F), p(y, b[0], zb));
                face(INK, p(x * 1.09F, a[0], za - .14F), p(x * 1.12F, a[0], -.47F),
                        p(y * 1.12F, b[0], -.47F), p(y * 1.09F, b[0], zb - .14F));
            }
            at(0, 0, .78F);
            yaw(13.5F);
            // Sickle-shaped eyes. The waterline turns white shortly before impact.
            stroke(INK, .14F, -.59F, 0, .23F, .41F, .018F, .098F);
            stroke(INK, .35F, -.17F, .01F, .45F, .22F, .124F, .084F);
            stroke(INK, .76F, .038F, .013F, .31F, .39F, .106F, .007F);
            int iris = m.pulse > .52F ? LIGHT : AQUA;
            stroke(AQUA, .16F, -.58F, .071F, .23F, .41F, .009F, .056F);
            stroke(iris, .35F, -.18F, .104F, .46F, .23F, .082F, .046F);
            stroke(iris, .76F, .03F, .105F, .30F, .36F, .057F, .005F);
            if (m.abyss > .35F) {
                stroke(SURF, .36F, -.21F, .045F, .33F, -.17F, .022F, .016F);
                stroke(AQUA, .69F, -.38F, .04F, .24F, .13F, .016F, .006F);
                stroke(AQUA, .37F, .03F, .038F, .19F, .33F, .011F, .025F);
                stroke(AQUA, .56F, .36F, .026F, .24F, .08F, .023F, .01F);
                stroke(SURF, .56F, .36F, .013F, -.09F, .42F, .02F, .007F);
            }
            end();
            crown();
            end();
        }
        at(0, .45F, .76F);
        gem(GOLD, BRASS, .205F, .39F, .162F);
        at(0, 0, .061F + m.pulse * .105F);
        gem(INK, DEEP, .18F, .333F, .178F);
        at(0, 0, .046F);
        gem(m.pulse > .4F ? LIGHT : AQUA, SURF, .16F, .3F, .19F);
        at(0, -.038F, .145F);
        gem(LIGHT, AQUA, .064F, .13F, .093F);
        if (m.pulse > .004F) {
            float r = .2F + (1 - m.pulse) * .5F;
            iris(AQUA, r, r + .023F, .14F, m.age * 8, 360, 16);
            for (int i = 0; i < 4; i++) {
                roll(90);
                spar(LIGHT, .15F + (i % 2 == 0 ? .31F : .96F) * m.pulse, .039F, .046F, .002F, .002F);
            }
        }
        end();
        end();
        end();
        end();
    }

    /** Six independently phased rays. The centre pair plants on the floor during
     * pursuit and rotates across the chest when it attacks. The other two pairs fold
     * along the flank, then unfurl into a tall fan in the second stance. */
    private void wing(int s, int row) {
        float cut = m.cut(s) - .58F * Math.abs(row);
        float load = ease(cut, -11, -5) - ease(cut, -4, 1);
        float follow = ease(cut, -4, 2) - ease(cut, 4, 12);
        float flap = Mth.sin(m.age * .139F - row * .71F);
        float walk = m.stride * s;
        float open = m.wings;
        float upper = row > 0 ? 1 : 0;
        float back = row == 0 ? 0 : 1;
        float anchor = .12F + row * (.49F + .24F * open) + .1F * flap * open;
        at(1.38F - .16F * back, anchor, .17F - 1.08F * back + .35F * walk);
        float pitch = -23 * (1 - open) + 7 * flap + 32 * m.tuck - 28 * follow + 9 * row * open;
        float reach = (row == 0 ? -31 + 6 * walk : 64 + row * 15) * (1 - open) +
                (-2 + 7 * flap + back * 12) * open;
        reach += load * 33 - follow * (94 + 44 * open) + 75 * m.tuck;
        float angle = row == 0 ? -22 + 6 * Math.abs(walk) : row * 6;
        angle = Mth.lerp(open, angle, row * 24 + 7 + 10 * upper + 6 * flap);
        angle += 27 * load + (row == 0 ? 6 : -4) * follow + 32 * m.flare - 8 * m.drop;
        yaw(reach);
        roll(angle);
        pitch(pitch);
        float length = Mth.lerp(open, row == 0 ? 1 : .86F, 1.49F + upper * .22F - (row < 0 ? .25F : 0));
        scale(length, 1.03F + .46F * open, 1.2F + open * .34F);
        float turn = 9 * flap * open + 21 * upper * open + (row == 0 ? -6 : 3) + 12 * load;
        float charge = Math.max(load, m.flare);
        blade(turn, charge, open);
        end();
    }

    private static final float[] FINS = {0, .78F, 1.58F, 2.35F, 3.01F, 3.62F, 4.15F};
    private static final float[] LEADING = {.27F, .54F, .59F, .46F, .28F, .11F, .08F};
    private static final float[] TRAILING = {-.38F, -.84F, -1.05F, -.91F, -.55F, -.23F, .065F};

    /** Cross sections share the same spine. Each station becomes a harder dorsal
     * blade, a beveled vein of gold, a blue sail and a pale trailing edge. */
    private void blade(float tip, float charge, float spread) {
        for (int i = 0; i < FINS.length - 1; i++) {
            float len = FINS[i + 1] - FINS[i];
            float a = LEADING[i], b = LEADING[i + 1], c = TRAILING[i], d = TRAILING[i + 1];
            float h = .34F - i * .052F, k = h - .052F;
            float f = i / 5F;
            roll((i == 0 ? 0 : 1.25F * (i - 1) * tip / 7) + 2.8F * spread * Mth.sin(m.age * .16F - i * .55F));
            int top = i == 5 ? EDGE : i % 2 == 0 ? AZURE : BLUE;
            int trim = charge > .5F ? LIGHT : i == 5 ? RIM : GOLD;
            int sail = i < 2 ? LAPIS : i < 4 ? AZURE : EDGE;
            float u = a - (a - c) * .28F, v = b - (b - d) * .28F;
            float e = c + (u - c) * .25F, j = d + (v - d) * .25F;
            for (int side = -1; side <= 1; side += 2) {
                at(0, 0, 0);
                scale(1, 1, side);
                face(top, p(0, u, h), p(len, v, k), p(len, b, k * .4F), p(0, a, h * .4F));
                face(sail, p(0, e, h * .7F), p(len, j, k * .7F), p(len, v, k), p(0, u, h));
                face(i % 2 == 0 ? MIST : SILK, p(0, c, .018F), p(len, d, .018F),
                        p(len, j, k * .7F), p(0, e, h * .7F));
                face(trim, p(0, a - .068F, h * .53F + .04F), p(len, b - .068F, k * .53F + .04F),
                        p(len, b + .01F, .4F * k), p(0, a + .01F, .4F * h));
                if (i < 5) {
                    float strip = (h + k) * .5F;
                    int vein = charge > .28F || m.abyss > .51F || spread > .5F ? AQUA : EDGE;
                    face(vein, p(0, u, h + .006F), p(len, v, k + .006F),
                            p(len, v + .038F, k + .006F), p(0, u + .038F, h + .006F));
                    face(vein, p(0, u, h + .011F), p(.69F * len, e, strip * .91F),
                            p(.75F * len, e, strip * .91F), p(.06F, u, h + .011F));
                    // A second ridge catches light when the wing turns edge-on.
                    at(.06F, u + .016F, h + .02F);
                    roll(-7 + (v - u) * 58);
                    spar(i % 2 == 0 ? BLUE : LAPIS, len * 1.08F, .145F - f * .086F, .082F, .02F, .034F);
                    end();
                    at(.21F * len, e + (u - e) * .52F, h * .93F);
                    gem(i % 2 == 0 ? RIM : SILK, vein, .046F, .082F, .055F);
                    end();
                }
                end();
            }
            face(top, p(0, a, h * .4F), p(len, b, k * .4F), p(len, b, -k * .4F), p(0, a, -h * .4F));
            face(DEEP, p(0, c, -.018F), p(len, d, -.018F), p(len, d, .018F), p(0, c, .018F));
            // Overlapping tassels along the flexible trailing edge.
            if (i != 5) {
                at(0, e, -.025F);
                roll(-46 + 12 * f + 9 * Mth.sin(m.age * .19F - i));
                spar(i == 0 ? BLUE : MIST, (.82F - f * .43F) * (1 + .19F * spread), .23F, .11F, .04F, .04F);
                end();
            }
            bones.translate(len, 0, 0);
        }
    }

    // Three banner tails per side lag behind the head. Their tips never all reverse together.
    private void veil(int side, int ribbon) {
        float phase = m.age * .15F + side * .64F - ribbon * 1.29F;
        at(.95F + ribbon * .19F, 1.02F - ribbon * .41F, 1.46F - ribbon * .12F);
        yaw(12 + ribbon * 6);
        roll(6 - ribbon * 8 - m.wings * (23 + ribbon * 5) + 15 * m.flare - side * m.bank * .67F);
        int links = 9 - ribbon;
        for (int i = 0; i < links; i++) {
            float wave = Mth.sin(phase - i * .92F);
            float taper = (.29F - ribbon * .04F) * (links - i) / links;
            yaw(3 + 6 * wave - side * m.twist * .1F);
            roll((i < 4 ? -4 : 5) + 11 * wave + m.tuck * 4);
            pitch(9 * Mth.sin(phase * .87F - i));
            int color = ribbon == 0 ? LAPIS : ribbon == 1 ? BLUE : AZURE;
            spar(color, .66F, taper, .074F, taper - .025F, .056F);
            at(0, taper * .71F, .079F);
            spar(ribbon == 0 ? GOLD : EDGE, .64F, .026F, .014F, .019F, .012F);
            end();
            bones.translate(.62F, 0, 0);
        }
        gem(m.abyss > .5F ? AQUA : EDGE, BLUE, .11F, .13F, .09F);
        end();
    }

    /** A ground stroke travels up the tail over several ticks. As the fan opens the
     * same vertebrae bend underneath the whale, bringing its flukes within reach. */
    private void spine() {
        float w = m.wings;
        at(0, -.01F, -1.42F + w * 1.29F);
        float fade = 1 - m.abyss;
        scale(fade, fade, fade);
        float fold = Mth.clamp((4.26F - m.height) / 2.8F, 0, 1) * w;
        pitch(-9 - w * 79 + m.tail * .26F - m.lean * .62F + 62 * fold);
        yaw(8 * m.beat - .64F * m.twist);
        float length = 1.05F - .64F * w;
        for (int i = 0; i < 7; i++) {
            float bend = Mth.sin(m.age * .13F - i * .53F);
            float r = 1.39F - i * .153F, next = r - .153F;
            pitch((1 - w) * (i < 3 ? 12 : 17) + 2.4F * bend + .06F * m.tail + 8 * fold);
            yaw((1 - w) * (2.1F + 4.3F * Mth.sin(m.age * .112F - i * .53F)));
            shell(i % 2 == 0 ? LAPIS : BLUE, i % 2 == 0 ? MIST : SILK, -length - .1F, next, next * .94F,
                    .04F, r, r * .94F);
            shell(i == 1 || i == 5 ? GOLD : EDGE, MIST, -.12F, r + .044F, r * .98F,
                    -.053F, r + .051F, r);
            at(0, r * .92F, -.17F);
            pitch(-37);
            gem(AZURE, BLUE, r * .48F, .48F, .47F);
            end();
            bones.translate(0, 0, -length);
        }
        // Tie the stroke to the final spine segment, keeping the flukes clear of the floor.
        pitch(-79 - 11 * w + 7 * m.beat);
        scale(1.13F - .44F * w, 1 - .49F * w, 1);
        flukes();
        end();
    }

    private void flukes() {
        for (int s = -1; s <= 1; s += 2) {
            at(0, 0, 0);
            scale(s * .78F, .97F, .8F);
            roll(24 + m.beat * 7 + m.flare * 8);
            yaw(4 + 9 * m.beat);
            blade(16 + 6 * m.beat, m.pulse, .72F);
            end();
        }
    }

    private void eclipse() {
        float pressure = m.flare * .11F - m.drop * .066F;
        at(0, (5.21F + pressure + m.beat * .13F) * m.abyss, -2.3F);
        scale(m.abyss, m.abyss, m.abyss);
        roll(m.bank * .45F);
        pitch(3 * m.breath - 5 * m.flare);
        // Two mirrored, articulated runs of scales rise into the fluke crest.
        for (int s = -1; s <= 1; s += 2) {
            at(0, 0, 0);
            scale(s, 1, 1);
            for (int i = 0; i < 13; i++) {
                float a = (i + .5F) * 180 / 13;
                float wave = Mth.sin(m.age * .15F - i * .61F + s * .4F);
                float r = 1.19F - i * .053F + .041F * wave;
                at(0, 0, 0);
                roll(a);
                bones.translate(0, -4.45F - pressure - .065F * wave, 0);
                yaw(90);
                roll(180);
                shell(i % 2 == 0 ? LAPIS : BLUE, MIST, -.82F, r, r, .78F, r * .92F, r * .95F);
                shell(i % 4 == 0 ? GOLD : AQUA, EDGE, .22F, r * 1.05F, r * 1.04F, .27F, r * 1.05F, r * 1.04F);
                at(0, r * .79F, 0);
                pitch(-23 + 12 * wave);
                gem(i % 2 == 0 ? AZURE : BLUE, LAPIS, .48F, .67F + .26F * m.flare, .81F);
                end();
                end();
            }
            end();
        }
        at(0, 4.21F, .94F);
        scale(.9F, 1.06F, .9F);
        pitch(-8);
        flukes();
        end();
        float radius = 2.84F + .37F * m.flare + .085F * m.beat + .22F * m.pulse;
        // Split the dark lens into a shallow biconvex volume so the rim is also
        // visible from the other side when a player circles behind the boss.
        at(0, 0, 0);
        scale(radius, radius, radius);
        shell(VOID, VOID, -.45F, .003F, .003F, -.21F, .88F, .88F);
        shell(INK, INK, -.21F, .88F, .88F, 0, 1, 1);
        shell(INK, INK, 0, 1, 1, .21F, .88F, .88F);
        shell(VOID, VOID, .21F, .88F, .88F, .45F, .003F, .003F);
        for (int side = -1; side <= 1; side += 2) {
            at(0, 0, 0);
            scale(1, 1, side);
            iris(AURA, .88F, .99F, .22F, 0, 360, 48);
            iris(AQUA, .96F, 1.02F, .221F, 0, 360, 48);
            iris(LIGHT, .982F, 1.007F, .222F, 0, 360, 48);
            for (int i = 0; i < 4; i++) {
                iris(SURF, 1.054F, 1.068F, .09F, i * 90 - m.age * 1.8F, 67, 9);
                iris(m.flare > .4F ? AQUA : AURA, .72F, .736F, .31F, i * 90 + m.age * 3, 39, 7);
            }
            end();
        }
        end();
        iris(SURF, 5.93F, 5.958F, -.3F, -4, 188, 48);
        for (int i = 0; i < 20; i++) {
            float a = i * 18 + m.age * 1.17F;
            float r = 5.96F + .18F * sin(8 * a);
            if (r * sin(a) < -4.96F) continue;
            at(r * cos(a), r * sin(a), .41F * sin(a * 4));
            roll(a);
            pitch(i * 31 + m.age * 2.2F);
            float size = i % 3 == 0 ? .2F : .106F;
            spar(i % 3 == 0 ? MIST : LAPIS, .28F, size, size, size, size);
            end();
        }
        end();
    }

    private void crown() {
        at(0, .87F, .61F);
        yaw(17);
        stroke(BRASS, 0, -.035F, 0, 1.27F, .19F, .11F, .095F);
        stroke(RIM, 0, .027F, .091F, 1.27F, .19F, .055F, .029F);
        stroke(GOLD, 0, .083F, .022F, .47F, .43F, .116F, .079F);
        stroke(RIM, .42F, .48F, .026F, .46F, -.06F, .085F, .066F);
        stroke(GOLD, .81F, .43F, 0, .53F, .34F, .178F, .13F);
        stroke(GOLD, 1.32F, .69F, 0, .11F, .48F, .142F, .006F);
        stroke(RIM, .89F, .55F, .16F, .50F, .22F, .056F, .013F);
        stroke(BRASS, .83F, .42F, .014F, -.24F, -.27F, .183F, .081F);
        at(.88F, .40F, .19F);
        gem(RIM, GOLD, .19F, .20F, .095F);
        end();
        end();
    }
}
