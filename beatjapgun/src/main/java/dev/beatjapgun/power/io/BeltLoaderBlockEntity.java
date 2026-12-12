package dev.beatjapgun.power.io;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jspecify.annotations.Nullable;

public final class BeltLoaderBlockEntity extends BlockEntity {
    private ItemStack sample = ItemStack.EMPTY;
    private @Nullable BeltLoaderPort port;
    long nextTransfer;

    BeltLoaderBlockEntity(BlockPos pos, BlockState state) {
        super(BeltLoaderBlock.ENTITY.get(), pos, state);
    }

    public ItemStack sample() { return sample; }

    void useSample(ServerLevel server, Player player, InteractionHand hand) {
        var held = player.getItemInHand(hand);
        if (held.isEmpty() && !sample.isEmpty()) {
            player.setItemInHand(hand, sample);
            sample = ItemStack.EMPTY;
        } else if (!held.isEmpty() && sample.isEmpty()) {
            sample = held.split(1);
        } else {
            hint(player);
            return;
        }
        setChanged();
        server.getChunkSource().blockChanged(worldPosition);
        hint(player);
    }

    private void hint(Player player) {
        player.sendOverlayMessage(sample.isEmpty() ? Component.translatable("block.beatjapgun.belt_loader.empty")
                : Component.translatable("block.beatjapgun.belt_loader.filter", sample.getHoverName()));
    }

    @Override public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server && !sample.isEmpty()) Block.popResource(server, pos, sample.copyAndClear());
        super.preRemoveSideEffects(pos, state);
    }

    private Direction facing() { return getBlockState().getValue(BeltLoaderBlock.FACING); }

    @Override public void setBlockState(BlockState state) {
        var old = facing();
        super.setBlockState(state);
        if (old != facing()) {
            port = null;
            invalidateCapabilities();
        }
    }

    private BeltLoaderPort port(ServerLevel server) {
        if (port == null) port = new BeltLoaderPort(this, server, facing());
        return port;
    }

    @Nullable BeltLoaderPort handler(@Nullable Direction side) {
        return side == facing().getOpposite() && level instanceof ServerLevel server ? port(server) : null;
    }

    void tick(ServerLevel server) {
        if ((server.getGameTime() - worldPosition.hashCode()) % BeltLoaderPort.INTERVAL == 0) port(server).pull();
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.store("sample", ItemStack.OPTIONAL_CODEC, sample);
        output.putLong("next_transfer", nextTransfer);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        sample = input.read("sample", ItemStack.OPTIONAL_CODEC).orElse(ItemStack.EMPTY);
        sample.limitSize(1);
        nextTransfer = input.getLongOr("next_transfer", 0);
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        return saveWithoutMetadata(registries);
    }
}
