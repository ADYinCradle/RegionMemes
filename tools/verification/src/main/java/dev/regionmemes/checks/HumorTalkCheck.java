package dev.regionmemes.checks;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.HumorSpeech;
import dev.regionalmemes.humor.RecentEvents;
import dev.regionalmemes.humor.Village;
import dev.regionalmemes.humor.Villages;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.Vec3;

final class HumorTalkCheck {
    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var pos = test.absolutePos(new BlockPos(2, 2, 2));
        // HumorCoreCheck registers village_plains in the same chunk when the two tests land side by side;
        // Villages.register then hands back that village with its own bounds, so use a separate structure id.
        var id = new Village.Id(Identifier.withDefaultNamespace("village_taiga"), ChunkPos.containing(pos));
        var village = Villages.get(level).register(level, id,
                BoundingBox.fromCorners(pos.offset(-1, -1, -1), pos.offset(2, 2, 2))).orElseThrow();
        test.assertTrue(village.setRegion(level, Humor.id("beijing")), "Could not configure the Beijing dialogue scenario");
        // Villager UUIDs are random and a share of them roll as migrants from other regions; keep a native.
        var beijing = java.util.Optional.of(Humor.id("beijing"));
        var candidate = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(2, 2, 2));
        for (int attempt = 0; attempt < 32 && !Humor.regionOf(candidate).equals(beijing); attempt++) {
            candidate.discard();
            candidate = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(2, 2, 2));
        }
        var villager = candidate;
        test.assertTrue(Humor.regionOf(villager).equals(beijing), "Could not spawn a native Beijing villager: " + Humor.regionOf(villager) + " " + Humor.origin(villager));
        var offers = new MerchantOffers();
        offers.add(new MerchantOffer(new ItemCost(Items.EMERALD, 4), new ItemStack(Items.BREAD), 16, 1, 0));
        villager.setOffers(offers);
        var player = test.makeMockServerPlayerInLevel();
        player.setPos(test.absoluteVec(new Vec3(3.5, 2, 2.5)));
        var attack = Humor.id("japanese_attack");
        var previous = RecentEvents.get(level, attack).orElse("");
        try {
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.EMERALD, 2));
            villager.mobInteract(player, InteractionHand.MAIN_HAND);
            test.assertTrue(player.getMainHandItem().getCount() == 1 && player.containerMenu == player.inventoryMenu,
                    "An errand must take one held item and consume the interaction");
            player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
            RegionalMemes.recordRecentEvent(level, attack, "Li Village");
            villager.mobInteract(player, InteractionHand.MAIN_HAND);
        } finally {
            RegionalMemes.recordRecentEvent(level, attack, previous);
        }
        test.runAfterDelay(130, () -> {
            test.assertTrue(player.containerMenu == player.inventoryMenu, "Trading opened before all four lines finished");
            villager.mobInteract(player, InteractionHand.MAIN_HAND);
            test.assertTrue(HumorSpeech.current(villager).orElseThrow().getContents() instanceof TranslatableContents line
                    && line.getKey().equals("meme.regional_memes.r07.3") && "Li Village".equals(line.getArgs()[0]),
                    "The final line lost the recent battle name or was reset by a repeated click");
        });
        test.runAfterDelay(161, () -> {
            try {
                test.assertTrue(player.containerMenu instanceof MerchantMenu, "The dialogue did not open the merchant menu");
            } finally {
                player.closeContainer();
                player.discard();
            }
            test.succeed();
        });
    }

    private HumorTalkCheck() {}
}
