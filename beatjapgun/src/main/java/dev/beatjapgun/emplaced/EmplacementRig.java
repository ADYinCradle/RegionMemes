package dev.beatjapgun.emplaced;

import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import java.util.EnumMap;
import net.minecraft.world.phys.Vec3;

// Pixel coordinates in the north-facing models, shared by rendering and particle placement.
public record EmplacementRig(double center, double y, double z, Vec3 delta, Vec3 tip) {
    private static final EnumMap<Kind, EmplacementRig> RIGS = new EnumMap<>(Kind.class);

    static {
        flat(Kind.MAXIM_TYPE24, 14.5, 10.15, .8, 16.5, -13.38);
        flat(Kind.TYPE92_HMG, 14.5, 10.15, .65, 15.7, -12.31);
        tilted(Kind.MORTAR_82, 2.48, 13.5, .6, 45, 24.05);
        tilted(Kind.TYPE89_DISCHARGER, 1.55, 10.7, .52, 32, 14.82);
        tilted(Kind.BARREL_PROJECTOR, 14, 16, .55, 35, 9.25);
        flat(Kind.TYPE92_INFANTRY_GUN, 9.8, -1.8, .64, 9.8, -8.68);
        flat(Kind.TYPE41_MOUNTAIN_GUN, 9.8236, -4.8376, .72, 12.12, -15.27);
        flat(Kind.BOFORS_75MM_MOUNTAIN_GUN, 10.783, 3.087, .78, 10.783, -15.63);
        flat(Kind.TYPE94_37MM_AT_GUN, 10.25, 5.95, .68, 10.25, -15.4);
        flat(Kind.PAK36, 10.0792, 5.4632, .73, 10.0792, -15.71);
        flat(Kind.TYPE96_150MM_HOWITZER, 9.1785, .922, .85, 10.57, -15.44);
        flat(Kind.SFH18, 7.665, 5.2335, .9, 7.665, -15.37);
    }

    private static void flat(Kind kind, double y, double z, double kick, double endY, double endZ) {
        RIGS.put(kind, new EmplacementRig(8, y, z, new Vec3(0, 0, kick), new Vec3(0, endY - y, endZ - z)));
    }

    private static void tilted(Kind kind, double y, double z, double kick, double degrees, double length) {
        double angle = Math.toRadians(degrees);
        var axis = new Vec3(0, Math.cos(angle), -Math.sin(angle));
        RIGS.put(kind, new EmplacementRig(kind.size() == 2 ? 16 : 8, y, z, axis.scale(-kick), axis.scale(length)));
    }

    public static EmplacementRig of(Kind kind) { return RIGS.get(kind); }

    public static float pitch(Kind kind, float rotation) {
        return kind.indirect() ? Math.clamp(rotation * .5F, -30, 40) : -rotation;
    }
}
