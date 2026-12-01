package dev.regionalmemes;

import java.util.Map;
import java.util.function.BiConsumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.BlockItemStateProperties;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Explosion;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jspecify.annotations.Nullable;

final class ShandongHeadTableBlock extends HorizontalDirectionalBlock {
    private static final EnumProperty<Part> PART = EnumProperty.create("part", Part.class);
    private static final Map<Direction, VoxelShape> TABLE_SHAPES = Shapes.rotateHorizontal(Shapes.or(
            box(.5, 12, .5, 15.5, 13, 15.5), box(1.5, 10.5, 1.5, 14.5, 12, 14.5),
            box(1.75, 0, 1.75, 3.5, 10.5, 3.5), box(1.75, 0, 12.5, 3.5, 10.5, 14.25),
            box(12.5, 0, 1.75, 14.25, 10.5, 3.5), box(12.5, 0, 12.5, 14.25, 10.5, 14.25)));
    private static final Map<Direction, VoxelShape> CHAIR_SHAPES = Shapes.rotateHorizontal(Shapes.or(
            box(6.5, 7, 3.5, 15.25, 8, 13.75),
            box(6.75, 0, 4, 8, 10, 5.25), box(13.75, 0, 4, 15, 10, 5.25),
            box(6.75, 0, 12.5, 8, 15.5, 13.75), box(13.75, 0, 12.5, 15, 15.5, 13.75),
            box(6.5, 10, 3.5, 8.25, 11, 13.75), box(13.5, 10, 3.5, 15.25, 11, 13.75),
            box(7.75, 9, 12.75, 14, 15, 13.5), box(6.5, 15, 12.25, 15.25, 16, 14),
            box(.75, 3, 8.5, 5.5, 4, 13.5), box(1, 0, 9, 2, 3, 13), box(4.25, 0, 9, 5.25, 3, 13)));

    ShandongHeadTableBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(PART, Part.TABLE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, PART);
    }

    @Override
    public @Nullable BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
        var properties = context.getItemInHand().getOrDefault(DataComponents.BLOCK_STATE, BlockItemStateProperties.EMPTY);
        state = properties.apply(state).setValue(PART, Part.TABLE);
        BlockPos chairPos = context.getClickedPos().relative(otherDirection(state));
        Level level = context.getLevel();
        if (!level.isInWorldBounds(chairPos) || !level.getWorldBorder().isWithinBounds(chairPos)
                || !level.getBlockState(chairPos).canBeReplaced(context)
                || !level.isUnobstructed(otherHalf(state), chairPos, CollisionContext.placementContext(context.getPlayer()))) {
            return null;
        }
        return state;
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
        BlockState table = state.setValue(PART, Part.TABLE);
        if (table != state) {
            level.setBlock(pos, table, UPDATE_CLIENTS | UPDATE_KNOWN_SHAPE);
        }
        level.setBlockAndUpdate(pos.relative(otherDirection(table)), otherHalf(table));
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
            Direction direction, BlockPos neighborPos, BlockState neighborState, RandomSource random) {
        if (direction == otherDirection(state) && neighborState != otherHalf(state)) {
            return Blocks.AIR.defaultBlockState();
        }
        return super.updateShape(state, level, ticks, pos, direction, neighborPos, neighborState, random);
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
        if (!level.isClientSide() && player.preventsBlockDrops() && state.getValue(PART) == Part.CHAIR) {
            BlockPos tablePos = pos.relative(otherDirection(state));
            if (level.getBlockState(tablePos) == otherHalf(state)) {
                level.setBlock(tablePos, Blocks.AIR.defaultBlockState(), UPDATE_ALL | UPDATE_SUPPRESS_DROPS);
            }
        }
        return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected void onExplosionHit(BlockState state, ServerLevel level, BlockPos pos, Explosion explosion,
            BiConsumer<ItemStack, BlockPos> dropConsumer) {
        if (state.getValue(PART) == Part.CHAIR) {
            BlockPos tablePos = pos.relative(otherDirection(state));
            BlockState table = otherHalf(state);
            if (level.getBlockState(tablePos) == table) {
                // Roll the table's explosion loot even when only the chair is hit.
                super.onExplosionHit(table, level, tablePos, explosion, dropConsumer);
                return;
            }
        }
        super.onExplosionHit(state, level, pos, explosion, dropConsumer);
    }

    @Override
    public void onDestroyedByPushReaction(BlockState state, Level level, BlockPos pos, Direction direction, FluidState fluid) {
        super.onDestroyedByPushReaction(state, level, pos, direction, fluid);
        level.getBlockState(pos).updateNeighbourShapes(level, pos, UPDATE_CLIENTS);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return (state.getValue(PART) == Part.TABLE ? TABLE_SHAPES : CHAIR_SHAPES).get(state.getValue(FACING));
    }

    private static Direction otherDirection(BlockState state) {
        Direction facing = state.getValue(FACING);
        return state.getValue(PART) == Part.TABLE ? facing.getOpposite() : facing;
    }

    private static BlockState otherHalf(BlockState state) {
        return state.setValue(PART, state.getValue(PART) == Part.TABLE ? Part.CHAIR : Part.TABLE);
    }

    private enum Part implements StringRepresentable {
        TABLE("table"), CHAIR("chair");

        private final String name;

        Part(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }
}
