package dev.beatjapgun.power;

import dev.beatjapgun.industry.SteelFurnaceBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import org.jspecify.annotations.Nullable;

public abstract class PoweredMachineBlock extends BaseEntityBlock {
    public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final BooleanProperty ACTIVE = BooleanProperty.create("active");
    public static final BooleanProperty DAMAGED = BooleanProperty.create("damaged");

    protected PoweredMachineBlock(Properties properties) {
        super(properties);
        var state = stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(DAMAGED, false);
        registerDefaultState(state.trySetValue(ACTIVE, false));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, ACTIVE, DAMAGED);
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    @Override protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }

    protected abstract BlockEntityType<? extends PoweredMachineBlockEntity> machineType();

    @Override public abstract PoweredMachineBlockEntity newBlockEntity(BlockPos pos, BlockState state);

    @Override public final <T extends BlockEntity> @Nullable BlockEntityTicker<T> getTicker(
            Level level, BlockState state, BlockEntityType<T> type) {
        if (!(level instanceof ServerLevel server) || type != machineType()) return null;
        return (world, pos, current, entity) -> ((PoweredMachineBlockEntity) entity).serverTick(server, current);
    }

    @Override protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        super.onPlace(state, level, pos, old, moved);
        if (level instanceof ServerLevel server && !old.is(this)) {
            PowerGrid.get(server).putNode(pos, PowerGrid.NodeKind.MACHINE);
        }
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        PowerGrid.get(level).removeNode(pos, PowerGrid.NodeKind.MACHINE);
        super.affectNeighborsAfterRemoval(state, level, pos, moved);
    }

    @Override public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        damageSmoke(state, level, pos, random);
    }

    public static void damageSmoke(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (state.getValue(DAMAGED)) level.addParticle(ParticleTypes.LARGE_SMOKE,
                pos.getX() + .25 + random.nextDouble() * .5, pos.getY() + 1.05,
                pos.getZ() + .25 + random.nextDouble() * .5, 0, .07, 0);
    }

    public static boolean setDamaged(ServerLevel level, BlockPos pos, boolean damaged) {
        if (!PowerGrid.isLoaded(level, pos)) return false;
        var state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof PoweredMachineBlock || state.getBlock() instanceof SteelFurnaceBlock)) return false;
        var updated = state.setValue(DAMAGED, damaged);
        if (damaged) updated = updated.trySetValue(ACTIVE, false);
        return updated != state && level.setBlock(pos, updated, Block.UPDATE_ALL);
    }
}
