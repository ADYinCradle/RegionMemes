package dev.beatjapgun.power.ropeway;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.WrenchItem;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.TriState;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class RopewayBlock extends HorizontalDirectionalBlock implements EntityBlock {
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);

    public static final DeferredBlock<RopewayBlock> STATION = register("ropeway_station", Shapes.or(
            box(0, 0, 0, 16, 3, 16), box(0, 3, 1, 3, 13, 15), box(13, 3, 1, 16, 13, 15),
            box(3, 5, 2, 13, 12, 9), box(3, 3, 9, 13, 13, 13), box(3, 10, 13, 13, 13, 15),
            box(3, 3, 13, 13, 5, 16), box(3, 13, 6, 13, 14, 14),
            box(4, 14, 6, 6, 16, 10), box(10, 14, 6, 12, 16, 10)));
    public static final DeferredBlock<RopewayBlock> TOWER = register("ropeway_tower", Shapes.or(
            box(2, 0, 12, 14, 1, 15), box(0, 0, 12, 2, 2, 16), box(14, 0, 12, 16, 2, 16),
            box(0, 2, 13, 2, 11, 16), box(14, 2, 13, 16, 11, 16),
            box(0, 11, 9, 3, 14, 16), box(13, 11, 9, 16, 14, 16),
            box(1, 14, 8, 3, 16, 11), box(13, 14, 8, 15, 16, 11)));
    public static final DeferredItem<SteelRopeItem> ROPE = ITEMS.registerItem("steel_rope", SteelRopeItem::new);
    private static final DeferredHolder<BlockEntityType<?>, BlockEntityType<Node>> NODE =
            ENTITIES.register("ropeway_node", () -> new BlockEntityType<>(Node::new, Set.of(STATION.get(), TOWER.get())));

    private final Map<Direction, VoxelShape> shapes;

    private static DeferredBlock<RopewayBlock> register(String id, VoxelShape north) {
        var block = BLOCKS.registerBlock(id, p -> new RopewayBlock(p, north), p -> p.strength(3.5F)
                .sound(SoundType.METAL).noOcclusion().requiresCorrectToolForDrops().pushReaction(PushReaction.IMMOVEABLE));
        ITEMS.registerSimpleBlockItem(block);
        return block;
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) ITEMS.getEntries().forEach(item -> e.accept(item.get()));
        });
        NeoForge.EVENT_BUS.addListener(RopewayBlock::sneakUse);
    }

    private RopewayBlock(Properties properties, VoxelShape north) {
        super(properties);
        shapes = Shapes.rotateHorizontal(north);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.get(state.getValue(FACING));
    }

    private static void sneakUse(PlayerInteractEvent.RightClickBlock event) {
        if (event.getUseBlock() == TriState.DEFAULT && event.getEntity().isSecondaryUseActive()
                && event.getItemStack().getItem() instanceof WrenchItem
                && event.getLevel().getBlockState(event.getPos()).getBlock() instanceof RopewayBlock)
            event.setUseBlock(TriState.TRUE);
    }

    @Override protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        boolean cut = stack.getItem() instanceof WrenchItem && player.isSecondaryUseActive();
        if (!cut && !stack.is(ROPE.get())) return super.useItemOn(stack, state, level, pos, player, hand, hit);
        if (!player.mayBuild() || !level.mayInteract(player, pos)) return InteractionResult.FAIL;
        if (level instanceof ServerLevel server) {
            if (cut) {
                int count = RopewayLines.get(server).disconnect(server, pos);
                player.sendOverlayMessage(Component.translatable(count == 0 ? "ropeway.beatjapgun.unlinked"
                        : "ropeway.beatjapgun.cut", count));
            } else ROPE.get().connect(server, player, stack, pos, this == STATION.get());
        }
        return InteractionResult.SUCCESS;
    }

    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) { return new Node(pos, state); }

    // Silent replacements can skip neighbor updates. Unloading keeps the original block in its chunk.
    private static final class Node extends BlockEntity {
        Node(BlockPos pos, BlockState state) { super(NODE.get(), pos, state); }

        @Override public void setRemoved() {
            if (level instanceof ServerLevel server) {
                var chunk = server.getChunkSource().getChunkNow(worldPosition.getX() >> 4, worldPosition.getZ() >> 4);
                if (chunk != null && !chunk.getBlockState(worldPosition).is(getBlockState().getBlock()))
                    RopewayLines.get(server).disconnect(server, worldPosition);
            }
            super.setRemoved();
        }
    }
}
