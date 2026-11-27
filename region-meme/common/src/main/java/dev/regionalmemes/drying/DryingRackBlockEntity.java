package dev.regionalmemes.drying;

import dev.regionalmemes.RegionalMemes;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class DryingRackBlockEntity extends BlockEntity {
    private ItemStack contents = ItemStack.EMPTY;
    private long readyAt;

    public DryingRackBlockEntity(BlockPos pos, BlockState state) {
        super(RegionalMemes.DRYING_RACK_ENTITY.get(), pos, state);
    }

    void hang(ItemStack stack, long readyAt) {
        this.contents = stack;
        this.readyAt = readyAt;
        setChanged();
    }

    long readyAt() { return readyAt; }

    ItemStack take() {
        ItemStack result = contents;
        hang(ItemStack.EMPTY, 0);
        return result;
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        contents = input.read("contents", ItemStack.CODEC).orElse(ItemStack.EMPTY);
        readyAt = input.getLongOr("ready_at", 0);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        if (!contents.isEmpty()) {
            output.store("contents", ItemStack.CODEC, contents);
            output.putLong("ready_at", readyAt);
        }
    }

    @Override
    public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server && !contents.isEmpty()) {
            Block.popResource(server, pos, take());
        }
    }
}
