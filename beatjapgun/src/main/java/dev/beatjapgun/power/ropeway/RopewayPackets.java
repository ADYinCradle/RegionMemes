package dev.beatjapgun.power.ropeway;

import dev.beatjapgun.BeatjapGun;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class RopewayPackets {
    // 32 KiB of positions plus at most 64 bounded display stacks, below the 1 MiB play payload limit.
    static final int NODES = 4096, LOADS = 64;
    public static final double SPEED = .3, GAP_TICKS = 20;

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

    // Never put arbitrary contents, text, or mod data from the inventory on the wire.
    static ItemStack display(RopewayCargo.Bucket bucket) {
        var original = bucket.stack();
        var stack = new ItemStack(original.getItem(), bucket.count());
        stack.copyFrom(DataComponents.MAX_STACK_SIZE, original);
        stack.copyFrom(DataComponents.MAX_DAMAGE, original);
        stack.copyFrom(DataComponents.DAMAGE, original);
        stack.copyFrom(DataComponents.DYED_COLOR, original);
        stack.copyFrom(DataComponents.BASE_COLOR, original);
        var potion = original.get(DataComponents.POTION_CONTENTS);
        if (potion != null) stack.set(DataComponents.POTION_CONTENTS, new PotionContents(
                Optional.empty(), Optional.of(potion.getColor()), List.of(), Optional.empty()));
        var model = original.get(DataComponents.ITEM_MODEL);
        if (model != null && model.toString().length() <= 256) stack.set(DataComponents.ITEM_MODEL, model);
        var data = original.get(DataComponents.CUSTOM_MODEL_DATA);
        if (data != null && data.floats().size() <= 64 && data.flags().size() <= 64 && data.colors().size() <= 64
                && data.strings().size() <= 16 && data.strings().stream().allMatch(s -> s.length() <= 128))
            stack.set(DataComponents.CUSTOM_MODEL_DATA, data);
        if (original.hasFoil() != stack.hasFoil()) stack.set(DataComponents.ENCHANTMENT_GLINT_OVERRIDE, original.hasFoil());
        return stack;
    }
}
