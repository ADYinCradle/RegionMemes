package dev.beatjapgun.power;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class WirePostBlockEntity extends BlockEntity {
    private List<BlockPos> clientLinks = List.of();

    WirePostBlockEntity(BlockPos pos, BlockState state) { super(WirePostBlock.ENTITY.get(), pos, state); }

    public List<BlockPos> links() {
        return level instanceof ServerLevel server ? PowerGrid.wireLinks(server, worldPosition) : clientLinks;
    }

    @Override public void onLoad() {
        super.onLoad();
        if (level instanceof ServerLevel server) WirePostBlock.refreshPower(server, worldPosition);
    }

    @Override public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server) PowerGrid.get(server).removePost(server, pos);
        super.preRemoveSideEffects(pos, state);
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        var tag = new CompoundTag();
        tag.store("links", BlockPos.CODEC.listOf(), links());
        return tag;
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        clientLinks = input.read("links", BlockPos.CODEC.listOf()).orElse(List.of());
    }
}
