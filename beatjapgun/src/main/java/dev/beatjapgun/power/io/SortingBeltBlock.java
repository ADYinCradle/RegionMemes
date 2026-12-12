package dev.beatjapgun.power.io;

import dev.beatjapgun.power.WrenchItem;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;

public final class SortingBeltBlock extends ConveyorBeltBlock {
    public enum Route implements StringRepresentable {
        PENDING, STRAIGHT, LEFT, RIGHT;

        static final EnumCodec<Route> CODEC = StringRepresentable.fromEnum(Route::values);

        @Override public String getSerializedName() { return name().toLowerCase(java.util.Locale.ROOT); }

        public Direction direction(Direction facing) {
            return switch (this) {
                case LEFT -> facing.getCounterClockWise();
                case RIGHT -> facing.getClockWise();
                default -> facing;
            };
        }
    }

    public static final EnumProperty<Route> TURN = EnumProperty.create("turn", Route.class, Route.LEFT, Route.RIGHT);

    SortingBeltBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState().setValue(TURN, Route.LEFT));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, TURN, SPEED);
    }

    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        if (mirror == Mirror.NONE) return state;
        return state.setValue(FACING, mirror.mirror(state.getValue(FACING))).cycle(TURN);
    }

    @Override protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        if (!level.mayInteract(player, pos)) return InteractionResult.FAIL;
        if (level instanceof ServerLevel server && level.getBlockEntity(pos) instanceof SortingBeltEntity sorter) {
            if (stack.getItem() instanceof WrenchItem) sorter.switchTurn(server, player);
            else sorter.useSample(server, player, hand);
        }
        return InteractionResult.SUCCESS;
    }
}
