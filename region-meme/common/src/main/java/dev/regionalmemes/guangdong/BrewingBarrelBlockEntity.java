package dev.regionalmemes.guangdong;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.guangdong.BrewingBarrelBlock.Stage;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class BrewingBarrelBlockEntity extends BlockEntity {
    private ItemStack ingredient = ItemStack.EMPTY;
    private ItemStack result = ItemStack.EMPTY;
    private long readyAt;

    public BrewingBarrelBlockEntity(BlockPos pos, BlockState state) {
        super(RegionalMemes.BREWING_BARREL_ENTITY.get(), pos, state);
    }

    void start(ItemStack ingredient, ItemStack result, long readyAt) {
        this.ingredient = ingredient;
        this.result = result;
        this.readyAt = readyAt;
        setChanged();
    }

    static void brewTick(Level level, BlockPos pos, BlockState state, BrewingBarrelBlockEntity barrel) {
        if (level.getGameTime() >= barrel.readyAt) {
            level.setBlockAndUpdate(pos, state.setValue(BrewingBarrelBlock.STAGE, Stage.READY));
        }
    }

    ItemStack takeContents(BlockState state) {
        ItemStack contents = state.getValue(BrewingBarrelBlock.STAGE) == Stage.READY ? result : ingredient;
        ingredient = ItemStack.EMPTY;
        result = ItemStack.EMPTY;
        readyAt = 0;
        setChanged();
        return contents;
    }

    @Override
    public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server) {
            Block.popResource(server, pos, takeContents(state));
        }
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        ingredient = input.read("ingredient", ItemStack.CODEC).orElse(ItemStack.EMPTY);
        result = input.read("result", ItemStack.CODEC).orElse(ItemStack.EMPTY);
        readyAt = input.getLongOr("ready_at", 0);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        if (!ingredient.isEmpty()) {
            output.store("ingredient", ItemStack.CODEC, ingredient);
            output.store("result", ItemStack.CODEC, result);
            output.putLong("ready_at", readyAt);
        }
    }
}
