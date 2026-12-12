package dev.tides.client;

import dev.tides.Move;
import net.minecraft.util.Mth;

/** The body recoils before the flukes and streamers follow. Angles are in degrees,
 * distances in blocks. Everything is sampled from server time, even mid-combo. */
final class WhaleMotion {
    final float age, t, wings, abyss, beat, stride, breath;
    final Move move;
    float height, surge, twist, lean, bank, flare, pulse, tail, tuck, drop;

    static float ease(float t, float start, float end) {
        float p = Mth.clamp((t - start) / (end - start), 0, 1);
        return p * p * (3 - p * 2);
    }

    private float ramp(float a, float b, float c, float d) {
        return ease(t, a, b) - ease(t, c, d);
    }

    private float flash(float impact) {
        return ramp(impact - 7, impact - 2, impact, impact + 3);
    }

    WhaleMotion(WhaleRenderer.Frame f) {
        age = f.ageInTicks;
        t = f.actionTime;
        move = f.action;
        float change = move == Move.SHIFT ? ease(t, 1, 21) : 1;
        wings = f.phase == 2 ? change : f.phase == 3 ? 1 - change : 0;
        abyss = f.phase == 3 ? change : 0;
        beat = Mth.sin(age * .139F);
        breath = Mth.sin(age * .099F);
        stride = f.speed * Mth.sin(f.gait) * (1 - wings);
        height = 1.79F + .085F * breath + 2.58F * wings + .21F * wings * beat
                + .135F * Math.abs(stride) - .125F * abyss;
        lean = 1.7F * breath + 4 * wings;
        twist = 4 * stride;
        bank = -3.5F * stride + 1.8F * beat;
        switch (move) {
            case SWEEP, ECHO, WINGS -> {
                swing(move.hit, -1);
                swing(move.second, move == Move.ECHO ? -1 : 1);
            }
            case LUNGE -> {
                float pull = ramp(0, move.hit - 5, move.hit - 3, move.hit + 1);
                float thrust = ramp(move.hit - 3, move.hit + 1, move.hit + 6, move.duration - 5);
                height -= .38F * pull + .29F * thrust;
                surge += .38F * thrust - .46F * pull;
                lean += 11 * pull - 6 * thrust;
                bank += 8 * pull - 5 * thrust;
                tail += 42 * pull - 33 * thrust;
                tuck = thrust;
                flare = pull;
                pulse = flash(move.hit);
            }
            case CRUSH, DIVE -> {
                boolean dive = move == Move.DIVE;
                float hit = move.hit;
                float coil = ramp(0, 4, 4, 11);
                float rise = ramp(4, hit - 7, hit - 5, hit + 1);
                drop = ramp(hit - 5, hit + 1, hit + 7, move.duration - 3);
                height += (dive ? 2.2F : .88F) * rise - .34F * coil - (.56F + wings * 2.14F) * drop;
                lean += 9 * coil - 21 * rise + 17 * drop;
                tail += -34 * rise + 26 * drop;
                surge += -.55F * rise + .42F * drop;
                flare = rise;
                tuck = dive ? ramp(hit - 4, hit, hit + 4, hit + 11) : 0;
                pulse = flash(hit);
            }
            case VOLLEY, FAN -> {
                boolean fan = move == Move.FAN;
                float aim = ramp(0, move.hit - 6, (fan ? move.hit : move.third) + 1, move.duration - 2);
                float kick = fan ? 1.5F * recoil(move.hit) : recoil(move.hit) + recoil(move.second) + recoil(move.third);
                height += (.11F - 1.18F * wings) * aim + .12F * kick;
                lean -= 4 * aim + 7 * kick;
                surge -= .37F * kick;
                tail += 24 * aim;
                pulse = fan ? flash(move.hit) : Math.max(flash(move.hit), Math.max(flash(move.second), flash(move.third)));
                flare = (fan ? .84F : .38F) * aim + .3F * kick;
            }
            case RAIN -> {
                float lift = ramp(0, 9, move.hit - 4, move.hit + 1);
                drop = ramp(move.hit - 3, move.hit + 1, move.hit + 4, move.duration - 4);
                height += 1.15F * lift - .53F * drop;
                lean += -27 * lift + 14 * drop;
                tail += 32 * lift - 18 * drop;
                flare = lift;
                pulse = flash(move.hit);
            }
            case GRAVITY, RIFT -> {
                boolean gravity = move == Move.GRAVITY;
                int hit = move.hit, second = move.second;
                float coil = ramp(0, hit - 5, hit - 4, hit) + .68F * ramp(hit + 2, second - 4, second - 3, second);
                drop = ramp(hit - 3, hit + 1, hit + 2, hit + 9) + ramp(second - 3, second, second + 4, move.duration);
                height += .62F * coil - .48F * drop;
                lean += -14 * coil + 13 * drop;
                bank += (gravity ? 0 : 13 * coil);
                pulse = Math.max(flash(hit), flash(second));
                flare = coil;
            }
            case SHIFT -> {
                float burst = ramp(0, 13, 13, 24);
                height += .57F * burst;
                lean -= 15 * burst;
                pulse = flare = burst;
            }
            default -> { }
        }
    }

    private float recoil(int hit) {
        return ramp(hit - 1, hit + 1, hit + 1, hit + 5);
    }

    private void swing(int hit, int side) {
        float rev = ramp(hit - 12, hit - 5, hit - 4, hit + 2);
        float cross = ramp(hit - 4, hit + 2, hit + 3, hit + 12);
        twist += side * (24 * rev - 29 * cross);
        bank += side * (11 * rev - 9 * cross);
        surge += .4F * cross - .18F * rev;
        height += .17F * rev - (.24F + 1.96F * wings) * cross;
        lean += 5 * cross - 4 * rev;
        tail += side * (18 * rev - 17 * cross);
        pulse = Math.max(pulse, flash(hit));
    }

    /** Local sweep time for one blade. During Echo the original blade repeats its cut. */
    float cut(int side) {
        return switch (move) {
            case SWEEP, WINGS -> t - (side < 0 ? move.hit : move.second);
            case ECHO -> side > 0 ? -100 : t - (t < (move.hit + move.second) * .5F ? move.hit : move.second);
            default -> -100;
        };
    }
}
