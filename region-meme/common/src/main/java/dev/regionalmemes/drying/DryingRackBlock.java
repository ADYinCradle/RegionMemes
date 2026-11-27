package dev.regionalmemes.drying;

import dev.regionalmemes.RegionalMemes;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.util.Prediction;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public final class DryingRackBlock extends BaseEntityBlock {
    public static final int DRYING_TICKS = 200;
    public static final EnumProperty<Load> LOAD = EnumProperty.create("load", Load.class);
    private static final TagKey<Item> FISH = inputTag("drying_fish");
    private static final TagKey<Item> MEAT = inputTag("drying_meat");
    private static final VoxelShape FRAME = Shapes.or(box(2, 0, 3, 4, 2, 13), box(12, 0, 3, 14, 2, 13),
            box(2, 2, 7, 4, 13, 9), box(12, 2, 7, 14, 13, 9), box(1, 13, 6, 15, 15, 10));
    private static final VoxelShape OUTLINE = Shapes.or(FRAME, box(4, 2, 7, 12, 13, 9));

    public enum Load implements StringRepresentable {
        EMPTY("empty"), FISH("fish"), MEAT("meat"), STINKY_FISH("stinky_fish"), CURED_MEAT("cured_meat");

        private final String name;

        Load(String name) { this.name = name; }

        @Override
        public String getSerializedName() { return name; }
    }

    public DryingRackBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState().setValue(LOAD, Load.EMPTY));
    }

    private static TagKey<Item> inputTag(String path) {
        return TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, path));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(LOAD);
    }

    @Override
    public DryingRackBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new DryingRackBlockEntity(pos, state);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return OUTLINE;
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return FRAME;
    }

    @Override
    protected InteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        if (!(level.getBlockEntity(pos) instanceof DryingRackBlockEntity rack)) {
            return InteractionResult.PASS;
        }
        Load load = state.getValue(LOAD);
        if (load == Load.STINKY_FISH || load == Load.CURED_MEAT) {
            if (level instanceof ServerLevel server) {
                ItemStack result = rack.take();
                server.setBlockAndUpdate(pos, state.setValue(LOAD, Load.EMPTY));
                player.getInventory().placeItemBackInInventory(result, Prediction.SERVER_ONLY);
            }
            return InteractionResult.SUCCESS_SERVER;
        }
        if (load != Load.EMPTY) {
            if (level instanceof ServerLevel) {
                player.sendOverlayMessage(Component.translatable("message.regional_memes.drying_rack.drying"));
            }
            return InteractionResult.SUCCESS_SERVER;
        }
        Load ingredient = held.is(FISH) ? Load.FISH : held.is(MEAT) ? Load.MEAT : Load.EMPTY;
        if (ingredient == Load.EMPTY || held.is(RegionalMemes.STINKY_FISH.get()) || held.is(RegionalMemes.CURED_MEAT.get())) {
            return InteractionResult.PASS;
        }
        if (level instanceof ServerLevel server) {
            rack.hang(held.consumeAndReturn(1, player), server.getGameTime() + DRYING_TICKS);
            server.setBlockAndUpdate(pos, state.setValue(LOAD, ingredient));
            server.scheduleTick(pos, this, DRYING_TICKS);
        }
        return InteractionResult.SUCCESS_SERVER;
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        Load load = state.getValue(LOAD);
        if ((load != Load.FISH && load != Load.MEAT) || !(level.getBlockEntity(pos) instanceof DryingRackBlockEntity rack)) {
            return;
        }
        // A tick from a dismantled rack may still be queued at this position.
        long remaining = rack.readyAt() - level.getGameTime();
        if (remaining > 0) {
            level.scheduleTick(pos, this, (int) Math.min(remaining, DRYING_TICKS));
            return;
        }
        boolean fish = load == Load.FISH;
        rack.hang(fish ? RegionalMemes.STINKY_FISH.toStack() : RegionalMemes.CURED_MEAT.toStack(), 0);
        level.setBlockAndUpdate(pos, state.setValue(LOAD, fish ? Load.STINKY_FISH : Load.CURED_MEAT));
    }
}
