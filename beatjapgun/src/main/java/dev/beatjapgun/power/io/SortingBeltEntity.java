package dev.beatjapgun.power.io;

import static dev.beatjapgun.power.io.SortingBeltBlock.TURN;

import dev.beatjapgun.power.io.SortingBeltBlock.Route;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class SortingBeltEntity extends ConveyorBeltEntity {
    private ItemStack sample = ItemStack.EMPTY;
    // Only the head can pass the midpoint. TURN holds the next choice, independent of this route.
    private Route route = Route.PENDING;
    private boolean alternate;

    SortingBeltEntity(BlockPos pos, BlockState state) { super(pos, state); }

    public ItemStack sample() { return sample; }
    @Override Route route() { return route; }

    boolean choose(ItemStack stack) {
        if (route != Route.PENDING) return false;
        alternate = sample.isEmpty();
        route = alternate || stack.is(sample.getItem()) ? getBlockState().getValue(TURN) : Route.STRAIGHT;
        return true;
    }

    void shipped(ServerLevel server) {
        route = Route.PENDING;
        if (alternate) toggle(server);
    }

    private void toggle(ServerLevel server) {
        alternate = false;
        server.setBlock(worldPosition, getBlockState().cycle(TURN), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }

    void switchTurn(ServerLevel server, Player player) {
        toggle(server);
        hint(player);
    }

    void useSample(ServerLevel server, Player player, InteractionHand hand) {
        var held = player.getItemInHand(hand);
        if (held.isEmpty() != sample.isEmpty()) {
            if (sample.isEmpty()) sample = held.split(1);
            else player.setItemInHand(hand, sample.copyAndClear());
            alternate = false;
            setChanged();
            server.getChunkSource().blockChanged(worldPosition);
        }
        hint(player);
    }

    private void hint(Player player) {
        var side = Component.translatable("block.beatjapgun.sorting_belt." + getBlockState().getValue(TURN).getSerializedName());
        player.sendOverlayMessage(sample.isEmpty() ? Component.translatable("block.beatjapgun.sorting_belt.empty", side)
                : Component.translatable("block.beatjapgun.sorting_belt.filter", sample.getHoverName(), side));
    }

    @Override public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server && !sample.isEmpty()) Block.popResource(server, pos, sample.copyAndClear());
        super.preRemoveSideEffects(pos, state);
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.store("sample", ItemStack.OPTIONAL_CODEC, sample);
        output.store("route", Route.CODEC, route);
        output.putBoolean("alternate", alternate);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        sample = input.read("sample", ItemStack.OPTIONAL_CODEC).orElse(ItemStack.EMPTY);
        sample.limitSize(1);
        route = empty() ? Route.PENDING : input.read("route", Route.CODEC).orElse(Route.PENDING);
        alternate = sample.isEmpty() && (route == Route.LEFT || route == Route.RIGHT) && input.getBooleanOr("alternate", false);
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, registries);
        output.store("sample", ItemStack.OPTIONAL_CODEC, sample);
        return output.buildResult();
    }
}
