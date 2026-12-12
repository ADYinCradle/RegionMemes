package dev.beatjapgun.power.io;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.io.SortingBeltBlock.Route;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.level.ChunkWatchEvent;
import net.neoforged.neoforge.network.PacketDistributor;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public record BeltMotion(long id, BlockPos pos, ItemStack stack, int progress, int step, Route route) implements CustomPacketPayload {
    private static final Route[] ROUTES = Route.values();
    public static final Type<BeltMotion> TYPE = new Type<>(Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "belt_motion"));
    public static final StreamCodec<RegistryFriendlyByteBuf, BeltMotion> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_LONG, BeltMotion::id, BlockPos.STREAM_CODEC, BeltMotion::pos,
            ItemStack.OPTIONAL_STREAM_CODEC, BeltMotion::stack, ByteBufCodecs.VAR_INT, BeltMotion::progress,
            ByteBufCodecs.VAR_INT, BeltMotion::step, ByteBufCodecs.idMapper(i -> ROUTES[i], Route::ordinal),
            BeltMotion::route, BeltMotion::new);

    @Override public Type<BeltMotion> type() { return TYPE; }

    void sendTo(ServerPlayer player) {
        if (player.connection.hasChannel(TYPE)) PacketDistributor.sendToPlayer(player, this);
    }

    @SubscribeEvent public static void sent(ChunkWatchEvent.Sent event) {
        for (var entity : event.getChunk().getBlockEntities().values()) {
            if (entity instanceof ConveyorBeltEntity belt) belt.snapshot(packet -> packet.sendTo(event.getPlayer()));
        }
    }
}
