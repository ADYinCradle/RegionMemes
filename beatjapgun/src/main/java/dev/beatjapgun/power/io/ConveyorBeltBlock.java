package dev.beatjapgun.power.io;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.PowerGrid;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.jspecify.annotations.Nullable;

public class ConveyorBeltBlock extends BaseEntityBlock {
    public enum Shape implements StringRepresentable {
        STRAIGHT, LEFT, RIGHT, UP;
        @Override public String getSerializedName() { return name().toLowerCase(java.util.Locale.ROOT); }
    }

    public enum Speed implements StringRepresentable {
        STOPPED(0), NORMAL(2), FAST(4);
        final int step;
        Speed(int step) { this.step = step; }
        @Override public String getSerializedName() { return name().toLowerCase(java.util.Locale.ROOT); }
    }

    private static final String ID = "conveyor_belt";
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);
    public static final DeferredBlock<ConveyorBeltBlock> BLOCK = BLOCKS.registerBlock(ID, ConveyorBeltBlock::new,
            p -> p.strength(1.5F).sound(SoundType.METAL).noOcclusion().pushReaction(PushReaction.IMMOVEABLE));
    public static final DeferredItem<BlockItem> ITEM = ITEMS.registerSimpleBlockItem(BLOCK);
    public static final DeferredBlock<SortingBeltBlock> SORTING = BLOCKS.registerBlock("sorting_belt", SortingBeltBlock::new,
            p -> p.strength(1.5F).sound(SoundType.METAL).noOcclusion().pushReaction(PushReaction.IMMOVEABLE));
    private static final DeferredItem<BlockItem> SORTING_ITEM = ITEMS.registerSimpleBlockItem(SORTING);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ConveyorBeltEntity>> ENTITY =
            ENTITIES.register(ID, () -> new BlockEntityType<>(ConveyorBeltBlock::createBelt, Set.of(BLOCK.get(), SORTING.get())));
    public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final EnumProperty<Shape> SHAPE = EnumProperty.create("shape", Shape.class);
    public static final EnumProperty<Speed> SPEED = EnumProperty.create("speed", Speed.class);
    private static final VoxelShape FLAT = box(0, 0, 0, 16, 8, 16);
    private static final Map<Direction, VoxelShape> RAMPS = Shapes.rotateHorizontal(ramp());
    private static final Direction[] SIDES = Direction.values();
    private static final ModConfigSpec.Builder CONFIG = new ModConfigSpec.Builder();
    static final ModConfigSpec.IntValue COST = CONFIG.comment("FE per tick for one connected conveyor line at fast speed.")
            .defineInRange("line_fe_per_tick", 1, 1, PowerGrid.TRANSFER_LIMIT);

    ConveyorBeltBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)
                .trySetValue(SHAPE, Shape.STRAIGHT).setValue(SPEED, Speed.NORMAL));
    }

    public static void register(IEventBus bus, ModContainer container) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        container.registerConfig(ModConfig.Type.SYNCED, CONFIG.build(), "beatjapgun-conveyor-server.toml");
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
                e.accept(ITEM);
                e.accept(SORTING_ITEM);
            }
        });
        bus.addListener((RegisterCapabilitiesEvent e) -> e.registerBlockEntity(Capabilities.Item.BLOCK, ENTITY.get(),
                (belt, side) -> side == Direction.UP || side == input(belt.getBlockState()) ? belt.inlet : null));
        bus.addListener((RegisterPayloadHandlersEvent e) ->
                e.registrar("2").playToClient(BeltMotion.TYPE, BeltMotion.CODEC));
    }

    private static ConveyorBeltEntity createBelt(BlockPos pos, BlockState state) {
        return state.getBlock() instanceof SortingBeltBlock ? new SortingBeltEntity(pos, state) : new ConveyorBeltEntity(pos, state);
    }

    @Override public ConveyorBeltEntity newBlockEntity(BlockPos pos, BlockState state) {
        return createBelt(pos, state);
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, SHAPE, SPEED);
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        var state = defaultBlockState().setValue(FACING, context.getHorizontalDirection());
        return state.hasProperty(SHAPE) ? state.setValue(SHAPE, shape(context.getLevel(), context.getClickedPos(), state)) : state;
    }

    @Override protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        if (mirror == Mirror.NONE) return state;
        var shape = state.getValue(SHAPE);
        return state.setValue(FACING, mirror.mirror(state.getValue(FACING))).setValue(SHAPE,
                shape == Shape.LEFT ? Shape.RIGHT : shape == Shape.RIGHT ? Shape.LEFT : shape);
    }

    private static VoxelShape ramp() {
        var shape = Shapes.empty();
        for (int z = 0; z < 16; z++) shape = Shapes.or(shape, box(0, 0, z, 16, 24 - z, z + 1));
        return shape;
    }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return isRamp(state) ? RAMPS.get(state.getValue(FACING)) : FLAT;
    }

    @Override public boolean collisionExtendsVertically(BlockState state, BlockGetter level, BlockPos pos, Entity entity) {
        return isRamp(state);
    }

    private static boolean isRamp(BlockState state) {
        return state.getValueOrElse(SHAPE, Shape.STRAIGHT) == Shape.UP;
    }

    public static Direction input(BlockState state) {
        var facing = state.getValue(FACING);
        return switch (state.getValueOrElse(SHAPE, Shape.STRAIGHT)) {
            case LEFT -> facing.getCounterClockWise();
            case RIGHT -> facing.getClockWise();
            default -> facing.getOpposite();
        };
    }

    public static BlockPos exit(BlockPos pos, BlockState state) {
        var front = pos.relative(state.getValue(FACING));
        return isRamp(state) ? front.above() : front;
    }

    private static boolean loaded(Level level, BlockPos pos) {
        return level instanceof ServerLevel server ? DirectTransfer.loadedChunk(server, pos) != null : level.hasChunkAt(pos);
    }

    private static boolean rises(Level level, BlockPos pos, BlockState state) {
        var facing = state.getValue(FACING);
        var front = pos.relative(facing);
        if (!level.getBlockState(pos.above()).isAir()) return false;
        if (!loaded(level, front)) return state.getValue(SHAPE) == Shape.UP;
        var low = level.getBlockState(front);
        if (low.hasBlockEntity()) return false;
        if (!low.isAir() && level.getCapability(Capabilities.Item.BLOCK, front, low, null, facing.getOpposite()) != null)
            return false;
        var high = level.getBlockState(front.above());
        if (high.getBlock() instanceof SortingBeltBlock) return high.getValue(FACING) == facing;
        if (high.is(BLOCK.get())) return high.getValue(FACING) != facing.getOpposite();
        return low.isCollisionShapeFullBlock(level, front) && (high.isAir() || high.hasBlockEntity());
    }

    private static boolean feeds(Level level, BlockPos pos, Direction side) {
        var from = pos.relative(side);
        if (!loaded(level, from)) return false;
        var state = level.getBlockState(from);
        if (state.getBlock() instanceof SortingBeltBlock) return state.getValue(FACING) != side;
        if (state.is(BLOCK.get())) return state.getValue(FACING) == side.getOpposite() && !rises(level, from, state);
        var lower = level.getBlockState(from.below());
        return lower.is(BLOCK.get()) && lower.getValue(FACING) == side.getOpposite() && rises(level, from.below(), lower);
    }

    static Shape shape(Level level, BlockPos pos, BlockState state) {
        if (rises(level, pos, state)) return Shape.UP;
        var facing = state.getValue(FACING);
        if (!loaded(level, pos.relative(input(state))) && state.getValue(SHAPE) != Shape.UP) return state.getValue(SHAPE);
        if (feeds(level, pos, facing.getOpposite())) return Shape.STRAIGHT;
        if (feeds(level, pos, facing.getCounterClockWise())) return Shape.LEFT;
        if (feeds(level, pos, facing.getClockWise())) return Shape.RIGHT;
        return Shape.STRAIGHT;
    }

    // SignalGetter's normal conductor check also reads blocks two steps away.
    static boolean stopped(ServerLevel level, BlockPos pos) {
        for (var side : SIDES) {
            var near = pos.relative(side);
            if (!loaded(level, near)) continue;
            var state = level.getBlockState(near);
            if (state.getSignal(level, near, side) > 0) return true;
            if (!state.shouldCheckWeakPower(level, near, side)) continue;
            for (var direction : SIDES) {
                var other = near.relative(direction);
                if (loaded(level, other) && level.getDirectSignal(other, direction) > 0) return true;
            }
        }
        return false;
    }

    @Override protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        if (old.is(this) && state.getValue(FACING) != old.getValue(FACING) && level instanceof ServerLevel server) {
            server.invalidateCapabilities(pos);
            PowerGrid.belts(server).invalidate();
        }
    }

    @Override protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighbor,
            @Nullable Orientation orientation, boolean moved) {
        if (level instanceof ServerLevel server && (stopped(server, pos) != (state.getValue(SPEED) == Speed.STOPPED)
                || state.hasProperty(SHAPE) && shape(level, pos, state) != state.getValue(SHAPE))) PowerGrid.belts(server).invalidate();
    }

    public static Vec3 point(BlockState state, double t) {
        var facing = state.getValue(FACING);
        var shape = state.getValueOrElse(SHAPE, Shape.STRAIGHT);
        var forward = facing.getUnitVec3();
        if (shape == Shape.LEFT || shape == Shape.RIGHT) {
            var side = input(state).getUnitVec3();
            double angle = t * Math.PI / 2;
            return new Vec3(.5, .5, .5).add(forward.scale(.5 * (1 - Math.cos(angle))))
                    .add(side.scale(.5 * (1 - Math.sin(angle))));
        }
        return new Vec3(.5, shape == Shape.UP ? .5 + t : .5, .5).add(forward.scale(t - .5));
    }

    @Override public void stepOn(Level level, BlockPos pos, BlockState state, Entity entity) {
        double speed = state.getValue(SPEED).step / 10.0;
        if (speed == 0 || !(entity instanceof LivingEntity)) return;
        var facing = state.getValue(FACING);
        var forward = facing.getUnitVec3();
        var delta = entity.position().subtract(Vec3.atCenterOf(pos));
        var shape = state.getValueOrElse(SHAPE, Shape.STRAIGHT);
        Vec3 motion;
        if (shape == Shape.LEFT || shape == Shape.RIGHT) {
            var side = input(state).getUnitVec3();
            double t = Math.atan2(.5 - delta.dot(side), .5 - delta.dot(forward)) * 2 / Math.PI + speed;
            var target = point(state, Math.min(1, t)).add(forward.scale(Math.max(0, t - 1)));
            motion = target.subtract(.5, .5, .5).subtract(delta).multiply(1, 0, 1);
            if (motion.length() > speed) motion = motion.normalize().scale(speed);
        } else {
            var side = facing.getClockWise().getUnitVec3();
            motion = forward.scale(speed).add(side.scale(Math.clamp(-delta.dot(side), -.1, .1)));
        }
        entity.setDeltaMovement(motion.x, entity.getDeltaMovement().y, motion.z);
    }
}
