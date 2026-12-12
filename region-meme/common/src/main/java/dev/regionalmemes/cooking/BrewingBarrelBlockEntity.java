package dev.regionalmemes.cooking;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.BrewingBarrelBlock.Stage;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;

public final class BrewingBarrelBlockEntity extends KitchenUtensilEntity {
    public BrewingBarrelBlockEntity(BlockPos pos, BlockState state) {
        super(RegionalMemes.BREWING_BARREL_ENTITY.get(), pos, state);
    }

    @Override
    protected void updateAppearance(ServerLevel server) {
        Stage stage = !batchResult().isEmpty() ? Stage.BREWING : stored(CookingMenu.RESULT_SLOT).isEmpty() ? Stage.EMPTY : Stage.READY;
        var state = getBlockState();
        if (state.getValue(BrewingBarrelBlock.STAGE) != stage) server.setBlockAndUpdate(worldPosition, state.setValue(BrewingBarrelBlock.STAGE, stage));
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        input.read("ingredient", ItemStack.CODEC).ifPresent(ingredient ->
                input.read("result", ItemStack.CODEC).ifPresent(result -> loadLegacy(ingredient, result,
                        input.getLongOr("ready_at", 0), BrewingBarrelBlock.BREWING_TICKS, getBlockState().getValue(BrewingBarrelBlock.STAGE) == Stage.READY)));
    }
}
