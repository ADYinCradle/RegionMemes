package dev.regionalmemes.guangdong;

import dev.regionalmemes.RegionalMemes;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Prediction;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import org.jspecify.annotations.Nullable;

public final class BrewingBarrelBlock extends BaseEntityBlock {
    public static final int BREWING_TICKS = 200;
    public static final EnumProperty<Stage> STAGE = EnumProperty.create("stage", Stage.class);

    public enum Stage implements StringRepresentable {
        EMPTY("empty"), BREWING("brewing"), READY("ready");

        private final String name;

        Stage(String name) { this.name = name; }

        @Override
        public String getSerializedName() { return name; }
    }

    public BrewingBarrelBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState().setValue(STAGE, Stage.EMPTY));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(STAGE);
    }

    @Override
    public BrewingBarrelBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new BrewingBarrelBlockEntity(pos, state);
    }

    @Override
    public <T extends BlockEntity> @Nullable BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        if (level.isClientSide() || state.getValue(STAGE) != Stage.BREWING) {
            return null;
        }
        return createTickerHelper(type, RegionalMemes.BREWING_BARREL_ENTITY.get(), BrewingBarrelBlockEntity::brewTick);
    }

    @Override
    protected InteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        Stage stage = state.getValue(STAGE);
        if (stage == Stage.EMPTY && !level.recipeAccess().propertySet(BarrelBrewingRecipe.INPUTS).test(held)) {
            return InteractionResult.PASS;
        }
        if (level instanceof ServerLevel server && server.getBlockEntity(pos) instanceof BrewingBarrelBlockEntity barrel) {
            switch (stage) {
                case EMPTY -> {
                    var input = new SingleRecipeInput(held);
                    var recipe = server.recipeAccess().getRecipeFor(RegionalMemes.BARREL_BREWING.get(), input, server);
                    if (recipe.isEmpty()) {
                        return InteractionResult.PASS;
                    }
                    ItemStack result = recipe.get().value().assemble(input);
                    barrel.start(held.consumeAndReturn(1, player), result, server.getGameTime() + BREWING_TICKS);
                    server.setBlockAndUpdate(pos, state.setValue(STAGE, Stage.BREWING));
                }
                case BREWING -> player.sendOverlayMessage(Component.translatable("message.regional_memes.brewing_barrel.brewing"));
                case READY -> {
                    ItemStack result = barrel.takeContents(state);
                    server.setBlockAndUpdate(pos, state.setValue(STAGE, Stage.EMPTY));
                    player.getInventory().placeItemBackInInventory(result, Prediction.SERVER_ONLY);
                }
            }
        }
        return InteractionResult.SUCCESS_SERVER;
    }
}
