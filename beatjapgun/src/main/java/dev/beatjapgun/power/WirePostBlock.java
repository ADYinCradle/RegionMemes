package dev.beatjapgun.power;

import dev.beatjapgun.BeatjapGun;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.jspecify.annotations.Nullable;

public final class WirePostBlock extends BaseEntityBlock {
    private static final String ID = "wire_post";
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);

    public static final DeferredBlock<WirePostBlock> BLOCK = BLOCKS.registerBlock(ID, WirePostBlock::new,
            p -> p.strength(1.5F).sound(SoundType.WOOD).noOcclusion().pushReaction(PushReaction.POPPED));
    public static final DeferredItem<BlockItem> ITEM = ITEMS.registerSimpleBlockItem(BLOCK);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<WirePostBlockEntity>> ENTITY =
            ENTITIES.register(ID, () -> new BlockEntityType<>(WirePostBlockEntity::new, Set.of(BLOCK.get())));
    public static final EnumProperty<Direction> FACING = EnumProperty.create("facing", Direction.class,
            Direction.UP, Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST);

    private static final ResourceKey<Item> COIL = ResourceKey.create(Registries.ITEM,
            Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "copper_wire_coil"));
    private static final Map<Direction, VoxelShape> SHAPES = Map.of(
            Direction.UP, Shapes.or(box(6, 0, 6, 10, 11, 10), box(2, 10, 6, 14, 16, 10)),
            Direction.NORTH, box(2, 3, 0, 14, 13, 9),
            Direction.EAST, box(7, 3, 2, 16, 13, 14),
            Direction.SOUTH, box(2, 3, 7, 14, 13, 16),
            Direction.WEST, box(0, 3, 2, 9, 13, 14));

    private record Selection(ResourceKey<Level> dimension, BlockPos pos) {}
    private static final Map<Player, Selection> SELECTIONS = new WeakHashMap<>();

    private WirePostBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.UP));
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        bus.addListener((RegisterCapabilitiesEvent e) -> MachineSabotage.register(e, ENTITY.get()));
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) e.accept(ITEM);
        });
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override public @Nullable BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction face = context.getClickedFace();
        if (face == Direction.DOWN) return null;
        var state = defaultBlockState().setValue(FACING, face == Direction.UP ? Direction.UP : face.getOpposite());
        return state.canSurvive(context.getLevel(), context.getClickedPos()) ? state : null;
    }

    @Override protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        Direction support = supportDirection(state);
        var attached = pos.relative(support);
        return level.getBlockState(attached).isFaceSturdy(level, attached, support.getOpposite());
    }

    @Override protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks,
            BlockPos pos, Direction side, BlockPos neighborPos, BlockState neighbor, RandomSource random) {
        return side == supportDirection(state) && !state.canSurvive(level, pos) ? Blocks.AIR.defaultBlockState() : state;
    }

    private static Direction supportDirection(BlockState state) {
        Direction facing = state.getValue(FACING);
        return facing == Direction.UP ? Direction.DOWN : facing;
    }

    @Override protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.setValue(FACING, mirror.mirror(state.getValue(FACING)));
    }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPES.get(state.getValue(FACING));
    }

    @Override public WirePostBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new WirePostBlockEntity(pos, state);
    }

    static ItemStack coilStack() { return new ItemStack(BuiltInRegistries.ITEM.getValueOrThrow(COIL)); }

    static boolean canConnect(ServerLevel level, BlockPos pos) {
        return PowerGrid.isLoaded(level, pos) && level.getBlockState(pos).is(BLOCK.get()) && !level.hasNeighborSignal(pos);
    }

    @Override protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        if (!stack.is(BuiltInRegistries.ITEM.getValueOrThrow(COIL))) {
            return super.useItemOn(stack, state, level, pos, player, hand, hit);
        }
        if (level instanceof ServerLevel server) {
            var previous = SELECTIONS.remove(player);
            if (previous == null || previous.dimension() != server.dimension()) {
                if (canConnect(server, pos)) SELECTIONS.put(player, new Selection(server.dimension(), pos.immutable()));
            } else if (PowerGrid.connectWire(server, previous.pos(), pos)) {
                // Creative players pay too, since the physical link always returns a coil when cut.
                stack.shrink(1);
            }
        }
        return InteractionResult.SUCCESS;
    }

    @Override protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        super.onPlace(state, level, pos, old, moved);
        if (level instanceof ServerLevel server && !old.is(this)) refreshPower(server, pos);
    }

    @Override protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighbor,
            @Nullable Orientation orientation, boolean moved) {
        if (level instanceof ServerLevel server) refreshPower(server, pos);
    }

    static void refreshPower(ServerLevel level, BlockPos pos) {
        var grid = PowerGrid.get(level);
        grid.putNode(pos, PowerGrid.NodeKind.POST);
        grid.postPowerChanged(level, pos, level.hasNeighborSignal(pos));
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        PowerGrid.get(level).removePost(level, pos);
        super.affectNeighborsAfterRemoval(state, level, pos, moved);
    }

    public static Vec3 wireAnchor(BlockState state) {
        var facing = state.getValue(FACING);
        if (facing == Direction.UP) return new Vec3(4.5 / 16, 15.5 / 16, .5);
        // One porcelain cap is 3.5 pixels off center on the crossarm.
        var side = facing.getClockWise();
        return new Vec3(.5 + (3.5 * side.getStepX() + .5 * facing.getStepX()) / 16, 12.5 / 16,
                .5 + (3.5 * side.getStepZ() + .5 * facing.getStepZ()) / 16);
    }
}
