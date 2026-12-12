package dev.regionalmemes.cooking;

import dev.regionalmemes.cooking.CookingRecipe.Technique;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.Shapes;

public final class BrewingBarrelBlock extends KitchenUtensilBlock {
    public static final int BREWING_TICKS = 200;
    public static final EnumProperty<Stage> STAGE = EnumProperty.create("stage", Stage.class);

    public enum Stage implements StringRepresentable {
        EMPTY("empty"), BREWING("brewing"), READY("ready");
        private final String name;
        Stage(String name) { this.name = name; }
        @Override
        public String getSerializedName() { return name; }
    }

    public BrewingBarrelBlock(Properties properties) {
        super(properties, Technique.FERMENT, Shapes.block());
        registerDefaultState(defaultBlockState().setValue(STAGE, Stage.EMPTY));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) { builder.add(STAGE); }
    @Override
    public BrewingBarrelBlockEntity newBlockEntity(BlockPos pos, BlockState state) { return new BrewingBarrelBlockEntity(pos, state); }
    @Override
    protected boolean acceptsHandLoading() { return true; }
}
