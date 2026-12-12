package dev.beatjapgun.power;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.io.ConveyorBeltBlock;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.jspecify.annotations.Nullable;

public final class PowerCableBlock extends Block {
    private static final String ID = "power_cable";
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);

    public static final DeferredBlock<PowerCableBlock> BLOCK = BLOCKS.registerBlock(ID, PowerCableBlock::new,
            p -> p.strength(.4F).sound(SoundType.METAL).noOcclusion().pushReaction(PushReaction.POPPED));
    public static final DeferredItem<BlockItem> ITEM = ITEMS.registerSimpleBlockItem(BLOCK);

    public static final BooleanProperty NORTH = BlockStateProperties.NORTH, EAST = BlockStateProperties.EAST,
            SOUTH = BlockStateProperties.SOUTH, WEST = BlockStateProperties.WEST;
    private static final Map<Direction, BooleanProperty> CONNECTIONS = Map.of(
            Direction.NORTH, NORTH, Direction.EAST, EAST, Direction.SOUTH, SOUTH, Direction.WEST, WEST);
    private static final Map<Direction, VoxelShape> ARMS = Map.of(
            Direction.NORTH, box(7, 0, 0, 9, 1, 7), Direction.EAST, box(9, 0, 7, 16, 1, 9),
            Direction.SOUTH, box(7, 0, 9, 9, 1, 16), Direction.WEST, box(0, 0, 7, 7, 1, 9));
    private static final VoxelShape CENTER = box(6, 0, 6, 10, 2, 10);

    private PowerCableBlock(Properties properties) {
        super(properties);
        var state = stateDefinition.any();
        for (var property : CONNECTIONS.values()) state = state.setValue(property, false);
        registerDefaultState(state);
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) e.accept(ITEM);
        });
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, EAST, SOUTH, WEST);
    }

    @Override public @Nullable BlockState getStateForPlacement(BlockPlaceContext context) {
        var level = context.getLevel();
        var pos = context.getClickedPos();
        return defaultBlockState().canSurvive(level, pos) ? connectedState(defaultBlockState(), level, pos) : null;
    }

    static BlockState connectedState(BlockState state, LevelReader level, BlockPos pos) {
        for (var connection : CONNECTIONS.entrySet()) {
            var other = pos.relative(connection.getKey());
            state = state.setValue(connection.getValue(), level.hasChunkAt(other)
                    && connects(level.getBlockState(other)));
        }
        return state;
    }

    @Override protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks,
            BlockPos pos, Direction side, BlockPos neighborPos, BlockState neighbor, RandomSource random) {
        if (side == Direction.DOWN && !state.canSurvive(level, pos)) return Blocks.AIR.defaultBlockState();
        var property = CONNECTIONS.get(side);
        return property == null ? state : state.setValue(property, connects(neighbor));
    }

    private static boolean connects(BlockState state) {
        return state.getBlock() instanceof ConveyorBeltBlock || PowerGrid.kindOf(state.getBlock()) != null;
    }

    @Override protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        var below = pos.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP);
    }

    @Override protected BlockState rotate(BlockState state, Rotation rotation) {
        var rotated = state;
        for (var side : CONNECTIONS.keySet()) {
            rotated = rotated.setValue(CONNECTIONS.get(rotation.rotate(side)), state.getValue(CONNECTIONS.get(side)));
        }
        return rotated;
    }

    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        var mirrored = state;
        for (var side : CONNECTIONS.keySet()) {
            mirrored = mirrored.setValue(CONNECTIONS.get(mirror.mirror(side)), state.getValue(CONNECTIONS.get(side)));
        }
        return mirrored;
    }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        var shape = CENTER;
        for (var side : ARMS.keySet()) if (state.getValue(CONNECTIONS.get(side))) shape = Shapes.or(shape, ARMS.get(side));
        return shape;
    }

    @Override protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        super.onPlace(state, level, pos, old, moved);
        if (level instanceof ServerLevel server && !old.is(this)) {
            PowerGrid.get(server).putNode(pos, PowerGrid.NodeKind.CABLE);
            if (connectedState(state, level, pos) != state) server.scheduleTick(pos, this, 1);
        }
    }

    @Override protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        var connected = connectedState(state, level, pos);
        if (connected != state) level.setBlock(pos, connected, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        PowerGrid.get(level).removeNode(pos, PowerGrid.NodeKind.CABLE);
        super.affectNeighborsAfterRemoval(state, level, pos, moved);
    }
}
