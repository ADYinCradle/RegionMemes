package dev.regionmemes.checks;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.MemeEvents;
import dev.regionalmemes.humor.Village;
import dev.regionalmemes.humor.Villages;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.storage.LevelData;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;

final class HumorCoreCheck {
    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var pos = test.absolutePos(new BlockPos(2, 2, 2));
        var id = new Village.Id(Identifier.withDefaultNamespace("village_plains"), ChunkPos.containing(pos));
        var villages = Villages.get(level);
        var assigned = Villages.assign(level, id).orElseThrow();
        var village = villages.register(level, id, BoundingBox.fromCorners(pos.offset(-1, -1, -1), pos.offset(2, 2, 2)))
                .orElseThrow();
        test.assertTrue(village.region().equals(assigned) && Villages.assign(level, id).orElseThrow().equals(assigned),
                "Region changed when the same start was registered");
        test.assertTrue(RegionalMemes.villageAt(level, pos).orElseThrow() == village, "Could not look up the registered village");
        test.assertTrue(village.setRegion(level, Humor.id("hebei")), "Could not configure a visiting merchant");
        Villager villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(2, 2, 2));
        var origin = RegionalMemes.regionOf(villager).orElseThrow();
        test.assertTrue(village.setRegion(level, Humor.id("beijing")), "Could not configure the Beijing trade scenario");
        var data = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        villager.saveWithoutId(data);
        var restored = EntityTypes.VILLAGER.create(level, EntitySpawnReason.COMMAND);
        restored.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), data.buildResult()));
        test.assertTrue(Humor.origin(restored).map(Humor.Origin::region).filter(origin::equals).isPresent(),
                "The assigned villager origin was not saved and restored");

        var offers = new MerchantOffers();
        offers.add(new MerchantOffer(new ItemCost(Items.EMERALD, 4), new ItemStack(Items.BREAD), 16, 1, 0));
        villager.setOffers(offers);
        var player = test.makeMockServerPlayerInLevel();
        try {
            player.setPos(test.absoluteVec(new net.minecraft.world.phys.Vec3(3.5, 2, 2.5)));
            player.setRespawnPosition(new ServerPlayer.RespawnConfig(
                    LevelData.RespawnData.of(level.dimension(), pos, 0, 0), false), false);
            test.assertValueEqual(price(test, villager, player), 6, "New resident must pay 1.5 times the price");
            player.closeContainer();
            player.setRespawnPosition(new ServerPlayer.RespawnConfig(
                    LevelData.RespawnData.of(level.dimension(), pos.offset(10, 0, 0), 0, 0), false), false);
            MemeEvents.recordResidence(player, village, 3 * MemeEvents.DAY);
            test.assertValueEqual(price(test, villager, player), 6, "A player with an outside respawn point is a visitor");
            player.closeContainer();
            player.setRespawnPosition(new ServerPlayer.RespawnConfig(
                    LevelData.RespawnData.of(level.dimension(), pos, 0, 0), false), false);
            MemeEvents.recordResidence(player, village, 3 * MemeEvents.DAY);
            test.assertValueEqual(price(test, villager, player), 4, "Three days of residence must restore vanilla pricing");
            test.assertValueEqual(offers.getFirst().getCostA().getCount(), 4, "Session changed the shared villager offer");
        } finally {
            player.closeContainer();
            player.discard();
        }
        test.succeed();
    }

    private static int price(GameTestHelper test, Villager villager, ServerPlayer player) {
        villager.mobInteract(player, InteractionHand.MAIN_HAND);
        if (!(player.containerMenu instanceof MerchantMenu menu) || menu.getOffers().isEmpty()) {
            throw test.assertionException("The villager did not open a merchant menu");
        }
        return menu.getOffers().getFirst().getCostA().getCount();
    }

    private HumorCoreCheck() {}
}
