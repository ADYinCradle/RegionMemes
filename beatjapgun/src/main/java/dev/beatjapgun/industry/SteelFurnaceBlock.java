package dev.beatjapgun.industry;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.MachineSabotage;
import dev.beatjapgun.power.PoweredMachineBlock;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.AbstractFurnaceBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;
import org.jspecify.annotations.Nullable;

public final class SteelFurnaceBlock extends AbstractFurnaceBlock {
    private static final String NAME = "steel_furnace";
    private static final String SMELTING = "steel_smelting";
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, BeatjapGun.MOD_ID);
    private static final DeferredRegister<RecipeType<?>> RECIPE_TYPES =
            DeferredRegister.create(Registries.RECIPE_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<RecipeSerializer<?>> RECIPE_SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, BeatjapGun.MOD_ID);

    public static final DeferredBlock<SteelFurnaceBlock> BLOCK = BLOCKS.registerBlock(NAME, SteelFurnaceBlock::new,
            () -> Properties.ofLegacyCopy(Blocks.BLAST_FURNACE));
    public static final DeferredItem<BlockItem> ITEM = ITEMS.registerSimpleBlockItem(BLOCK);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SteelFurnaceBlockEntity>> BLOCK_ENTITY =
            BLOCK_ENTITIES.register(NAME, () -> new BlockEntityType<>(SteelFurnaceBlockEntity::new, Set.of(BLOCK.get())));
    public static final DeferredHolder<MenuType<?>, MenuType<SteelFurnaceMenu>> MENU =
            MENUS.register(NAME, () -> new MenuType<>(SteelFurnaceMenu::new, FeatureFlags.VANILLA_SET));
    public static final DeferredHolder<RecipeType<?>, RecipeType<SteelSmeltingRecipe>> RECIPE_TYPE =
            RECIPE_TYPES.register(SMELTING, id -> new RecipeType<>() {
                @Override public String toString() { return id.toString(); }
            });
    static final DeferredHolder<RecipeSerializer<?>, RecipeSerializer<SteelSmeltingRecipe>> RECIPE_SERIALIZER =
            RECIPE_SERIALIZERS.register(SMELTING, () -> SteelSmeltingRecipe.SERIALIZER);

    private SteelFurnaceBlock(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState().setValue(PoweredMachineBlock.DAMAGED, false));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(PoweredMachineBlock.DAMAGED);
    }

    @Override public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        PoweredMachineBlock.damageSmoke(state, level, pos, random);
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BLOCK_ENTITIES.register(bus);
        MENUS.register(bus);
        RECIPE_TYPES.register(bus);
        RECIPE_SERIALIZERS.register(bus);
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) e.accept(ITEM);
        });
        bus.addListener((RegisterCapabilitiesEvent e) -> {
            e.registerBlockEntity(Capabilities.Item.BLOCK, BLOCK_ENTITY.get(), WorldlyContainerWrapper::new);
            MachineSabotage.register(e, BLOCK_ENTITY.get());
        });
    }

    @Override public SteelFurnaceBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SteelFurnaceBlockEntity(pos, state);
    }

    @Override protected void openContainer(Level level, BlockPos pos, Player player) {
        if (level.getBlockEntity(pos) instanceof SteelFurnaceBlockEntity furnace) player.openMenu(furnace);
    }

    @Override public <T extends BlockEntity> @Nullable BlockEntityTicker<T> getTicker(
            Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide() || state.getValue(PoweredMachineBlock.DAMAGED) ? null
                : createTickerHelper(type, BLOCK_ENTITY.get(), SteelFurnaceBlockEntity::serverTick);
    }

    @Override protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, Direction side) {
        return level.getBlockEntity(pos) instanceof SteelFurnaceBlockEntity furnace ? furnace.comparatorSignal() : 0;
    }
}
