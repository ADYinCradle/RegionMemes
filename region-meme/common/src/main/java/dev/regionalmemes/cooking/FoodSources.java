package dev.regionalmemes.cooking;

import dev.regionalmemes.RegionalMemes;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class FoodSources {
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(RegionalMemes.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(RegionalMemes.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES = DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, RegionalMemes.MOD_ID);
    public static final DeferredBlock<SoyCrop> SOY_CROP = BLOCKS.registerBlock("soybean_crop", SoyCrop::new,
            p -> p.noCollision().noOcclusion().randomTicks().instabreak().sound(SoundType.CROP));
    public static final DeferredBlock<FoodSourceBlock> RAT_HUTCH = source("rat_hutch", FoodSourceBlock.Kind.HUTCH);
    public static final DeferredBlock<FoodSourceBlock> CICADA_BED = source("cicada_bed", FoodSourceBlock.Kind.ROOTS);
    public static final DeferredBlock<FoodSourceBlock> FISH_TRAP = source("fish_trap", FoodSourceBlock.Kind.TRAP);
    public static final DeferredBlock<FoodSourceBlock> SALT_PAN = source("salt_pan", FoodSourceBlock.Kind.PAN);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<FoodSourceEntity>> SOURCE = ENTITIES.register("food_source",
            () -> new BlockEntityType<>(FoodSourceEntity::new, RAT_HUTCH.get(), CICADA_BED.get(), FISH_TRAP.get(), SALT_PAN.get()));

    private static DeferredBlock<FoodSourceBlock> source(String id, FoodSourceBlock.Kind kind) {
        var block = BLOCKS.registerBlock(id, p -> new FoodSourceBlock(p, kind), p -> p.strength(1.5F).sound(SoundType.WOOD).noOcclusion());
        ITEMS.registerSimpleBlockItem(block);
        return block;
    }

    static void register(IEventBus bus) {
        for (var name : List.of("salt", "cicada_egg_twig", "washed_rat", "washed_cicada", "dried_cod", "soaked_cod", "salted_pork",
                "smoked_pork", "wheat_flour", "dough", "dumpling_wrapper", "raw_dumpling", "soaked_soybeans", "cooked_soybeans",
                "bean_brick", "mature_bean_brick", "soy_wheat_cake", "soy_koji", "soy_mash", "grain_mash", "grain_wine", "vinegar_mash")) {
            ITEMS.registerSimpleItem(name);
        }
        ITEMS.registerSimpleItem("brine_bucket", p -> p.stacksTo(1).craftRemainder(Items.BUCKET));
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
    }

    private FoodSources() {}
}
