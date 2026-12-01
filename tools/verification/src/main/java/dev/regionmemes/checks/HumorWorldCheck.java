package dev.regionmemes.checks;

import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.HumorSpeech;
import dev.regionalmemes.humor.MemeEvents;
import dev.regionalmemes.humor.Village;
import dev.regionalmemes.humor.Villages;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.clock.WorldClocks;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class HumorWorldCheck {
    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var center = test.absolutePos(new BlockPos(2, 2, 2));
        var id = new Village.Id(Identifier.parse("regionmemes_checks:henan_iron_fixture"), ChunkPos.containing(center));
        var village = Villages.get(level).register(level, id, BoundingBox.fromCorners(
                center.offset(-2, -1, -2), center.offset(2, 3, 2))).orElseThrow();
        test.assertTrue(village.setRegion(level, Humor.id("henan")), "Could not configure the Henan test village");

        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(2, 2, 2));
        villager.setVillagerData(villager.getVillagerData().withProfession(level.registryAccess(), VillagerProfession.TOOLSMITH));
        var vanillaOffers = new MerchantOffers();
        vanillaOffers.add(new MerchantOffer(new ItemCost(Items.EMERALD), new ItemStack(Items.STONE_PICKAXE), 4, 1, 0));
        villager.setOffers(vanillaOffers);

        var door = new BlockPos(3, 2, 2);
        var cauldron = new BlockPos(1, 2, 3);
        test.setBlock(door.below(), Blocks.STONE);
        test.setBlock(door, Blocks.AIR);
        test.setBlock(door.above(), Blocks.AIR);
        test.setBlock(cauldron, Blocks.CAULDRON);
        var player = test.makeMockServerPlayerInLevel();
        player.setGameMode(GameType.SURVIVAL);
        player.setPos(test.absoluteVec(new Vec3(1.5, 2, 1.5)));
        var scrap = BuiltInRegistries.ITEM.get(Humor.id("scrap_iron")).orElseThrow().value();

        var clock = level.registryAccess().lookupOrThrow(Registries.WORLD_CLOCK).getOrThrow(WorldClocks.OVERWORLD);
        var clockManager = level.clockManager();
        long now = level.getOverworldClockTime();
        try {
            // Put the placement on the previous day while leaving the shared clock unchanged between game ticks.
            clockManager.setTotalTicks(clock, now - MemeEvents.DAY);
            var held = new ItemStack(Items.IRON_DOOR);
            player.setItemInHand(InteractionHand.MAIN_HAND, held);
            var pos = test.absolutePos(door);
            var hit = new BlockHitResult(Vec3.atBottomCenterOf(pos), Direction.UP, pos.below(), false);
            test.assertTrue(held.useOn(new UseOnContext(player, InteractionHand.MAIN_HAND, hit)).consumesAction(),
                    "The player could not place the iron door");
            test.assertTrue(test.getBlockState(door).is(Blocks.IRON_DOOR), "Iron vanished as soon as it was placed");
            villager.mobInteract(player, InteractionHand.MAIN_HAND);
            test.assertTrue(player.containerMenu instanceof MerchantMenu menu
                    && menu.getOffers().stream().noneMatch(offer -> offer.getResult().is(scrap)), "Scrap was sold before the theft");
        } catch (RuntimeException exception) {
            player.discard();
            throw exception;
        } finally {
            player.closeContainer();
            clockManager.setTotalTicks(clock, now);
        }

        test.runAfterDelay(65, () -> {
            try {
                test.assertTrue(test.getBlockState(door).isAir() && test.getBlockState(door.above()).isAir(),
                        "The player-placed door was not removed after a night");
                test.assertTrue(test.getBlockState(cauldron).is(Blocks.CAULDRON), "The untracked cauldron was removed");
                villager.mobInteract(player, InteractionHand.MAIN_HAND);
                if (!(player.containerMenu instanceof MerchantMenu menu)) {
                    throw test.assertionException("The smith did not open a merchant menu");
                }
                var scrapOffer = menu.getOffers().stream().filter(offer -> offer.getResult().is(scrap)).findFirst()
                        .orElseThrow(() -> test.assertionException("No scrap appeared in the smith's offers"));
                menu.setSelectionHint(menu.getOffers().indexOf(scrapOffer));
                test.assertTrue(HumorSpeech.current(villager).filter(Component.translatable("meme.regional_memes.r03.2")::equals)
                        .isPresent(), "Selecting scrap did not trigger the smith's response");
                test.assertValueEqual(vanillaOffers.size(), 1, "The extra offer altered the villager's original stock");
                test.succeed();
            } finally {
                player.closeContainer();
                player.discard();
            }
        });
    }

    private HumorWorldCheck() {}
}
