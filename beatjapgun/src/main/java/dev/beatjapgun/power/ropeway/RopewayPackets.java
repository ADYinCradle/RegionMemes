package dev.beatjapgun.power.ropeway;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.CargoDisplay;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class RopewayPackets {
    // 32 KiB of positions plus at most 64 bounded display stacks, below the 1 MiB play payload limit.
    static final int NODES = 4096, LOADS = 64;

    @SubscribeEvent public static void register(RegisterPayloadHandlersEvent event) {
        event.registrar("1").playToClient(Page.TYPE, Page.CODEC)
                .playToClient(Motion.TYPE, Motion.CODEC).playToClient(Forget.TYPE, Forget.CODEC);
    }

    public record Load(double travel, ItemStack stack) {
        static final StreamCodec<RegistryFriendlyByteBuf, Load> CODEC = StreamCodec.composite(
                ByteBufCodecs.DOUBLE, Load::travel, ItemStack.STREAM_CODEC, Load::stack, Load::new);
    }

    public record Page(ResourceKey<Level> dimension, long id, boolean last, long tick, boolean running,
                       List<BlockPos> nodes, List<Load> loads) implements CustomPacketPayload {
        public static final Type<Page> TYPE = new Type<>(Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "ropeway_page"));
        static final StreamCodec<RegistryFriendlyByteBuf, Page> CODEC = StreamCodec.composite(
                ResourceKey.streamCodec(Registries.DIMENSION), Page::dimension, ByteBufCodecs.VAR_LONG, Page::id,
                ByteBufCodecs.BOOL, Page::last, ByteBufCodecs.VAR_LONG, Page::tick, ByteBufCodecs.BOOL, Page::running,
                BlockPos.STREAM_CODEC.apply(ByteBufCodecs.list(NODES)), Page::nodes,
                Load.CODEC.apply(ByteBufCodecs.list(LOADS)), Page::loads, Page::new);
        @Override public Type<Page> type() { return TYPE; }
    }

    public record Motion(long id, long tick, boolean running, boolean delivered, int headCount,
                         ItemStack dispatch) implements CustomPacketPayload {
        public static final Type<Motion> TYPE = new Type<>(Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "ropeway_motion"));
        static final StreamCodec<RegistryFriendlyByteBuf, Motion> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_LONG, Motion::id, ByteBufCodecs.VAR_LONG, Motion::tick, ByteBufCodecs.BOOL, Motion::running,
                ByteBufCodecs.BOOL, Motion::delivered, ByteBufCodecs.VAR_INT, Motion::headCount,
                ItemStack.OPTIONAL_STREAM_CODEC, Motion::dispatch, Motion::new);
        @Override public Type<Motion> type() { return TYPE; }
    }

    public record Forget(long id) implements CustomPacketPayload {
        public static final Type<Forget> TYPE = new Type<>(Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "ropeway_forget"));
        static final StreamCodec<RegistryFriendlyByteBuf, Forget> CODEC = ByteBufCodecs.VAR_LONG.map(Forget::new, Forget::id).cast();
        @Override public Type<Forget> type() { return TYPE; }
    }

    static ItemStack display(RopewayCargo.Bucket bucket) {
        return CargoDisplay.stack(bucket.stack());
    }
}
