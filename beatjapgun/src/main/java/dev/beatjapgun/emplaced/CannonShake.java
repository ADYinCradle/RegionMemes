package dev.beatjapgun.emplaced;

import dev.beatjapgun.armory.Armory;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.network.PacketDistributor;

public record CannonShake(float degrees) implements CustomPacketPayload {
    public static final Type<CannonShake> TYPE = new Type<>(Armory.id("cannon_shake"));

    @Override public Type<CannonShake> type() { return TYPE; }

    static void impact(EmplacementImpactEvent shot) {
        if (shot.kind.machineGun() || !EmplacementConfig.SHAKE_ENABLED.get()) return;
        switch (shot.kind) {
            case TYPE94_37MM_AT_GUN, PAK36 -> send(shot, 16, .95);
            case TYPE89_DISCHARGER -> send(shot, 20, 1.15);
            case TYPE92_INFANTRY_GUN, TYPE41_MOUNTAIN_GUN, BOFORS_75MM_MOUNTAIN_GUN -> send(shot, 26, 1.5);
            case MORTAR_82 -> send(shot, 30, 1.75);
            case BARREL_PROJECTOR -> send(shot, 34, 2);
            case TYPE96_150MM_HOWITZER, SFH18 -> send(shot, 42, 2.5);
        }
    }

    private static void send(EmplacementImpactEvent shot, int radius, double degrees) {
        double range = radius * EmplacementConfig.SHAKE_RANGE.get();
        double peak = degrees * EmplacementConfig.SHAKE_STRENGTH.get();
        if (peak == 0 || range == 0) return;
        var end = shot.impact.getLocation();
        for (var player : ((ServerLevel) shot.operator.level()).players()) {
            var eye = player.getEyePosition();
            // Both ends happen together. Only the stronger pulse reaches this player.
            double distanceSq = Math.min(eye.distanceToSqr(shot.origin), eye.distanceToSqr(end));
            if (distanceSq >= range * range || !player.connection.hasChannel(TYPE)) continue;
            PacketDistributor.sendToPlayer(player, new CannonShake((float) (peak * (1 - Math.sqrt(distanceSq) / range))));
        }
    }
}
