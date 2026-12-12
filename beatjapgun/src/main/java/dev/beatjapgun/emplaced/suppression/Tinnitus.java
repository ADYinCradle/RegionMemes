package dev.beatjapgun.emplaced.suppression;

import dev.beatjapgun.armory.Armory;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;

public record Tinnitus(int ticks, float volume, float reduction) implements CustomPacketPayload {
    public static final Type<Tinnitus> TYPE = new Type<>(Armory.id("tinnitus"));
    public static final StreamCodec<RegistryFriendlyByteBuf, Tinnitus> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, Tinnitus::ticks, ByteBufCodecs.FLOAT, Tinnitus::volume,
            ByteBufCodecs.FLOAT, Tinnitus::reduction, Tinnitus::new);

    @Override public Type<Tinnitus> type() { return TYPE; }

    static void send(ServerPlayer player, boolean heavy, double scale) {
        if (!SuppressionConfig.TINNITUS.get() || !player.connection.hasChannel(TYPE)) return;
        var ring = heavy ? SuppressionConfig.HEAVY_RING : SuppressionConfig.LIGHT_RING;
        if (ring.volume().get() == 0) return;
        PacketDistributor.sendToPlayer(player, new Tinnitus(Math.max(4, (int) Math.ceil(ring.ticks().get() * scale)),
                (float) (ring.volume().get() * scale), (float) (ring.reduction().get() * scale)));
    }
}
