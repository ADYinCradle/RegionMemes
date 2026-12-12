package dev.regionalmemes.drying;

import dev.regionalmemes.cooking.CookingRecipe.Technique;
import dev.regionalmemes.cooking.KitchenUtensilBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public final class DryingRackBlock extends KitchenUtensilBlock {
    public static final int DRYING_TICKS = 200;
    public static final EnumProperty<Load> LOAD = EnumProperty.create("load", Load.class);
    private static final VoxelShape FRAME = Shapes.or(box(2, 0, 3, 4, 2, 13), box(12, 0, 3, 14, 2, 13),
            box(2, 2, 7, 4, 13, 9), box(12, 2, 7, 14, 13, 9), box(1, 13, 6, 15, 15, 10));

    public enum Load implements StringRepresentable {
        EMPTY("empty"), FISH("fish"), MEAT("meat"), STINKY_FISH("stinky_fish"), CURED_MEAT("cured_meat"), CAKE("cake");
        private final String name;
        Load(String name) { this.name = name; }
        @Override
        public String getSerializedName() { return name; }
    }

    public DryingRackBlock(Properties properties) {
        super(properties, Technique.DRY, Shapes.or(FRAME, box(4, 2, 7, 12, 13, 9)));
        registerDefaultState(defaultBlockState().setValue(LOAD, Load.EMPTY));
    }
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) { builder.add(LOAD); }
    @Override
    public DryingRackBlockEntity newBlockEntity(BlockPos pos, BlockState state) { return new DryingRackBlockEntity(pos, state); }
    @Override
    protected boolean acceptsHandLoading() { return true; }
    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) { return FRAME; }
}
