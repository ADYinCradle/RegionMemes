package dev.regionalmemes.drying;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.KitchenUtensilEntity;
import dev.regionalmemes.drying.DryingRackBlock.Load;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;

public final class DryingRackBlockEntity extends KitchenUtensilEntity {
    public DryingRackBlockEntity(BlockPos pos, BlockState state) {
        super(RegionalMemes.DRYING_RACK_ENTITY.get(), pos, state);
    }

    @Override
    protected void updateAppearance(ServerLevel server) {
        var output = stored(CookingMenu.RESULT_SLOT);
        Load load = Load.EMPTY;
        if (!batchResult().isEmpty()) {
            load = batchResult().is(RegionalMemes.STINKY_FISH.get()) ? Load.FISH : Load.MEAT;
        } else if (!output.isEmpty()) {
            load = output.is(RegionalMemes.STINKY_FISH.get()) ? Load.STINKY_FISH : Load.CURED_MEAT;
        }
        var state = getBlockState();
        if (state.getValue(DryingRackBlock.LOAD) != load) server.setBlockAndUpdate(worldPosition, state.setValue(DryingRackBlock.LOAD, load));
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        input.read("contents", ItemStack.CODEC).ifPresent(stack -> {
            var load = getBlockState().getValue(DryingRackBlock.LOAD);
            boolean finished = load == Load.STINKY_FISH || load == Load.CURED_MEAT;
            var output = finished ? stack : load == Load.FISH ? RegionalMemes.STINKY_FISH.toStack() : RegionalMemes.CURED_MEAT.toStack();
            loadLegacy(stack, output, input.getLongOr("ready_at", 0), DryingRackBlock.DRYING_TICKS, finished);
        });
    }
}
