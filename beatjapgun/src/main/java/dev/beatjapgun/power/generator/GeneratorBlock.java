package dev.beatjapgun.power.generator;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.PoweredMachineBlockEntity;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUtils;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;
import org.jspecify.annotations.Nullable;

public final class GeneratorBlock extends PoweredMachineBlock {
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, BeatjapGun.MOD_ID);

    public static final DeferredBlock<GeneratorBlock> STEAM = register(GeneratorKind.STEAM);
    public static final DeferredBlock<GeneratorBlock> CHARCOAL = register(GeneratorKind.CHARCOAL);
    public static final DeferredBlock<GeneratorBlock> DIESEL = register(GeneratorKind.DIESEL);
    public static final DeferredBlock<GeneratorBlock> WATER_WHEEL = register(GeneratorKind.WATER_WHEEL);
    public static final DeferredBlock<GeneratorBlock> WIND = register(GeneratorKind.WIND);
    static final DeferredHolder<BlockEntityType<?>, BlockEntityType<FuelGeneratorBlockEntity>> FUEL_ENTITY =
            ENTITIES.register("fuel_generator", () -> new BlockEntityType<>(FuelGeneratorBlockEntity::new,
                    Set.of(STEAM.get(), CHARCOAL.get(), DIESEL.get())));
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<AmbientGeneratorBlockEntity>> AMBIENT_ENTITY =
            ENTITIES.register("ambient_generator", () -> new BlockEntityType<>(AmbientGeneratorBlockEntity::new,
                    Set.of(WATER_WHEEL.get(), WIND.get())));
    public static final DeferredHolder<MenuType<?>, MenuType<GeneratorMenu>> FUEL_MENU =
            MENUS.register("fuel_generator", () -> IMenuTypeExtension.create(GeneratorMenu::new));
    public static final DeferredHolder<MenuType<?>, MenuType<GeneratorMenu>> AMBIENT_MENU =
            MENUS.register("ambient_generator", () -> IMenuTypeExtension.create(GeneratorMenu::new));

    final GeneratorKind kind;

    private static DeferredBlock<GeneratorBlock> register(GeneratorKind kind) {
        var block = BLOCKS.registerBlock(kind.id, p -> new GeneratorBlock(p, kind), p -> p.strength(3.5F)
                .sound(SoundType.METAL).noOcclusion().requiresCorrectToolForDrops().pushReaction(PushReaction.IMMOVEABLE));
        ITEMS.registerSimpleBlockItem(block);
        return block;
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        MENUS.register(bus);
        PoweredMachineBlockEntity.registerEnergy(bus, FUEL_ENTITY);
        PoweredMachineBlockEntity.registerEnergy(bus, AMBIENT_ENTITY);
        bus.addListener((RegisterCapabilitiesEvent e) ->
                e.registerBlockEntity(Capabilities.Item.BLOCK, FUEL_ENTITY.get(), WorldlyContainerWrapper::new));
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) ITEMS.getEntries().forEach(item -> e.accept(item.get()));
        });
    }

    private GeneratorBlock(Properties properties, GeneratorKind kind) {
        super(properties);
        this.kind = kind;
    }

    @Override protected BlockEntityType<? extends PoweredMachineBlockEntity> machineType() {
        return kind.ambient() ? AMBIENT_ENTITY.get() : FUEL_ENTITY.get();
    }

    @Override public GeneratorBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return kind.ambient() ? new AmbientGeneratorBlockEntity(pos, state) : new FuelGeneratorBlockEntity(pos, state);
    }

    @Override public @Nullable BlockState getStateForPlacement(BlockPlaceContext context) {
        if (kind.ambient() && !AmbientGeneratorBlockEntity.canPlace(context.getLevel(), context.getClickedPos(), kind))
            return null;
        return super.getStateForPlacement(context);
    }

    @Override protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        if (kind != GeneratorKind.STEAM || !stack.is(Items.WATER_BUCKET))
            return super.useItemOn(stack, state, level, pos, player, hand, hit);
        if (level instanceof ServerLevel && level.getBlockEntity(pos) instanceof FuelGeneratorBlockEntity boiler) {
            if (boiler.fillBucket()) {
                player.setItemInHand(hand, ItemUtils.createFilledResult(stack, player, new ItemStack(Items.BUCKET), false));
            } else player.openMenu(boiler);
        }
        return InteractionResult.SUCCESS;
    }

    @Override protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (!level.isClientSide()) player.openMenu(getMenuProvider(state, level, pos));
        return InteractionResult.SUCCESS;
    }

    @Override protected boolean hasAnalogOutputSignal(BlockState state) { return true; }

    @Override protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, Direction side) {
        return level.getBlockEntity(pos) instanceof GeneratorBlockEntity generator ? generator.comparatorSignal() : 0;
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        super.affectNeighborsAfterRemoval(state, level, pos, moved);
        Containers.updateNeighboursAfterDestroy(state, level, pos);
    }
}
