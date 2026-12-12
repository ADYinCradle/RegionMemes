package dev.beatjapgun.emplaced;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jspecify.annotations.Nullable;

// Only the anchor owns an item and a block entity. Cell indices are part of the save format.
public final class EmplacementPart extends Block {
    private static final BlockPos[] OFFSETS = {
            BlockPos.ZERO, new BlockPos(1, 0, 0), new BlockPos(0, 0, 1), new BlockPos(1, 0, 1),
            new BlockPos(-1, 0, -1), new BlockPos(0, 0, -1), new BlockPos(1, 0, -1),
            new BlockPos(-1, 0, 0), new BlockPos(-1, 0, 1)
    };
    private static final IntegerProperty CELL = IntegerProperty.create("cell", 1, OFFSETS.length - 1);
    private static final VoxelShape OUTLINE = box(0, 0, 0, 16, 6, 16);

    public EmplacementPart(Properties properties) { super(properties); }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(CELL);
    }

    @Override protected RenderShape getRenderShape(BlockState state) { return RenderShape.INVISIBLE; }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return OUTLINE;
    }

    static boolean loaded(Level level, BlockPos pos) {
        return level.isInValidBounds(pos) && level.getChunkSource().getChunkNow(pos.getX() >> 4, pos.getZ() >> 4) != null;
    }

    public static boolean supported(LevelReader level, BlockPos pos) {
        var below = pos.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP);
    }

    static int count(Kind kind) { return kind.size() * kind.size(); }
    static BlockPos cell(BlockPos anchor, int index) { return anchor.offset(OFFSETS[index]); }
    static BlockState part(int index) { return Armory.EMPLACEMENT_PART.get().defaultBlockState().setValue(CELL, index); }

    static boolean mayRemove(Level level, BlockPos anchor, Kind kind, Player player) {
        for (int i = 0; i < count(kind); i++) {
            var pos = cell(anchor, i);
            if (!level.mayInteract(player, pos)) return false;
        }
        return true;
    }

    enum Layout { INTACT, INCOMPLETE, UNLOADED }

    static Layout layout(Level level, BlockPos anchor, Kind kind) {
        for (int i = 0; i < count(kind); i++) {
            var pos = cell(anchor, i);
            if (!loaded(level, pos)) return Layout.UNLOADED;
            if (!supported(level, pos) || i != 0 && level.getBlockState(pos) != part(i)) return Layout.INCOMPLETE;
        }
        return Layout.INTACT;
    }

    public static void checkLoaded(ServerLevel level, BlockPos anchor, Kind kind) {
        switch (layout(level, anchor, kind)) {
            case INCOMPLETE -> level.destroyBlock(anchor, true);
            case UNLOADED -> level.scheduleTick(anchor, level.getBlockState(anchor).getBlock(), 20);
            case INTACT -> {}
        }
    }

    static void clear(ServerLevel level, BlockPos anchor, Kind kind) {
        for (int i = 1; i < count(kind); i++) {
            var pos = cell(anchor, i);
            if (loaded(level, pos) && level.getBlockState(pos) == part(i))
                level.setBlock(pos, Blocks.AIR.defaultBlockState(), UPDATE_CLIENTS | UPDATE_KNOWN_SHAPE);
        }
    }

    private static BlockPos anchor(BlockState state, BlockPos pos) {
        return pos.subtract(OFFSETS[state.getValue(CELL)]);
    }

    public static @Nullable EmplacementBlockEntity stationAt(Level level, BlockPos pos) {
        if (!loaded(level, pos)) return null;
        var state = level.getBlockState(pos);
        if (state.is(Armory.EMPLACEMENT_PART.get())) return owner(state, level, pos);
        return level.getBlockEntity(pos) instanceof EmplacementBlockEntity station ? station : null;
    }

    private static @Nullable EmplacementBlockEntity owner(BlockState state, Level level, BlockPos pos) {
        var anchor = anchor(state, pos);
        return loaded(level, anchor) ? stationAt(level, anchor, state.getValue(CELL)) : null;
    }

    private static @Nullable EmplacementBlockEntity stationAt(Level level, BlockPos anchor, int index) {
        return level.getBlockEntity(anchor) instanceof EmplacementBlockEntity station
                && index < count(station.kind) ? station : null;
    }

    @Override protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        var station = owner(state, level, pos);
        return station == null ? InteractionResult.FAIL : station.getBlockState().useItemOn(stack, level, player, hand,
                hit.withPosition(station.getBlockPos()));
    }

    @Override protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!player.isWithinBlockInteractionRange(pos, 0)) return InteractionResult.FAIL;
        var station = owner(state, level, pos);
        return station == null ? InteractionResult.FAIL : station.getBlockState().useWithoutItem(level, player,
                hit.withPosition(station.getBlockPos()));
    }

    @Override public boolean onDestroyedByPlayer(BlockState state, Level level, BlockPos pos, Player player,
            ItemStack tool, boolean willHarvest, FluidState fluid) {
        // The client's prediction only covers the clicked cell, not the remote anchor.
        if (level.isClientSide()) return false;
        var station = owner(state, level, pos);
        if (station == null || !station.canRemove(player)) return false;
        return level.destroyBlock(station.getBlockPos(), willHarvest, player);
    }

    @Override protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks,
            BlockPos pos, Direction side, BlockPos neighborPos, BlockState neighbor, RandomSource random) {
        return side == Direction.DOWN && !supported(level, pos) ? Blocks.AIR.defaultBlockState() : state;
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        if (level.restoringBlockSnapshots) return;
        var station = owner(state, level, pos);
        if (station != null) level.destroyBlock(station.getBlockPos(), true);
    }

    // A distant anchor can be removed while this chunk is asleep.
    @Override protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moved) {
        if (level instanceof ServerLevel && !ChunkPos.containing(pos).equals(ChunkPos.containing(anchor(state, pos))))
            level.scheduleTick(pos, this, 20);
    }

    @Override protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        var anchor = anchor(state, pos);
        if (loaded(level, anchor) && stationAt(level, anchor, state.getValue(CELL)) == null) level.removeBlock(pos, false);
        else level.scheduleTick(pos, this, 20);
    }
}
