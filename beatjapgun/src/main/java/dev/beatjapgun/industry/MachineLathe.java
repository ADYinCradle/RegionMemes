package dev.beatjapgun.industry;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.PoweredMachineBlockEntity;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;

public final class MachineLathe extends PoweredMachineBlock {
    private static final String ID = "machine_lathe";
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, BeatjapGun.MOD_ID);
    private static final DeferredRegister<RecipeType<?>> TYPES = DeferredRegister.create(Registries.RECIPE_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<RecipeSerializer<?>> SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, BeatjapGun.MOD_ID);

    public static final DeferredBlock<MachineLathe> BLOCK = BLOCKS.registerBlock(ID, MachineLathe::new,
            p -> p.strength(3.5F).sound(SoundType.METAL).requiresCorrectToolForDrops());
    public static final DeferredItem<BlockItem> ITEM = ITEMS.registerSimpleBlockItem(BLOCK);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<LatheBlockEntity>> ENTITY =
            ENTITIES.register(ID, () -> new BlockEntityType<>(LatheBlockEntity::new, Set.of(BLOCK.get())));
    public static final DeferredHolder<MenuType<?>, MenuType<LatheMenu>> MENU =
            MENUS.register(ID, () -> IMenuTypeExtension.create(LatheMenu::new));
    public static final DeferredHolder<RecipeType<?>, RecipeType<LatheRecipe>> RECIPE_TYPE =
            TYPES.register("lathe", () -> RecipeType.simple(Armory.id("lathe")));
    public static final DeferredHolder<RecipeSerializer<?>, RecipeSerializer<LatheRecipe>> RECIPE_SERIALIZER =
            SERIALIZERS.register("lathe", () -> new RecipeSerializer<>(LatheRecipe.CODEC, LatheRecipe.STREAM_CODEC));

    private MachineLathe(Properties properties) { super(properties); }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        MENUS.register(bus);
        TYPES.register(bus);
        SERIALIZERS.register(bus);
        PoweredMachineBlockEntity.registerEnergy(bus, ENTITY);
        bus.addListener((RegisterCapabilitiesEvent e) ->
                e.registerBlockEntity(Capabilities.Item.BLOCK, ENTITY.get(), WorldlyContainerWrapper::new));
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) e.accept(ITEM);
        });
    }

    @Override protected BlockEntityType<LatheBlockEntity> machineType() { return ENTITY.get(); }

    @Override public LatheBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new LatheBlockEntity(pos, state);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide()) player.openMenu(getMenuProvider(state, level, pos));
        return InteractionResult.SUCCESS;
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moving) {
        super.affectNeighborsAfterRemoval(state, level, pos, moving);
        Containers.updateNeighboursAfterDestroy(state, level, pos);
    }

    @Override protected boolean hasAnalogOutputSignal(BlockState state) { return true; }

    @Override protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, Direction direction) {
        return level.getBlockEntity(pos) instanceof LatheBlockEntity lathe ? lathe.outputSignal() : 0;
    }
}
