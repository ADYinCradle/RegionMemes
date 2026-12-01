package dev.regionmemes.checks;

import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.Village;
import dev.regionalmemes.humor.Villages;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.Vec3;

final class HumorTradeCheck {
    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var relative = new BlockPos(2, 2, 2);
        var pos = test.absolutePos(relative);
        var id = new Village.Id(Identifier.withDefaultNamespace("village_savanna"), ChunkPos.containing(pos)); // own id: see HumorTalkCheck
        var village = Villages.get(level).register(level, id,
                BoundingBox.fromCorners(pos.offset(-1, -1, -1), pos.offset(2, 2, 2))).orElseThrow();
        test.assertTrue(village.setRegion(level, Humor.id("qingdao")), "Could not set up a Qingdao village");

        var fisherman = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, relative);
        fisherman.setVillagerData(fisherman.getVillagerData().withProfession(level.registryAccess(), VillagerProfession.FISHERMAN));
        var offers = new MerchantOffers();
        offers.add(new MerchantOffer(new ItemCost(Items.EMERALD, 3), new ItemStack(Items.COD), 16, 1, 0));
        fisherman.setOffers(offers);
        var platter = BuiltInRegistries.ITEM.getOptional(Humor.id("shrimp_platter")).orElseThrow();
        var player = test.makeMockServerPlayerInLevel();
        try {
            player.setGameMode(GameType.SURVIVAL);
            player.setPos(test.absoluteVec(new Vec3(3.5, 2, 2.5)));
            var inventory = player.getInventory();
            inventory.setSelectedSlot(0);
            inventory.setItem(0, new ItemStack(Items.IRON_SWORD));
            inventory.setItem(9, new ItemStack(Items.EMERALD, 7));
            inventory.setItem(35, new ItemStack(Items.COBBLESTONE, 64));
            player.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
            player.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
            fisherman.mobInteract(player, InteractionHand.MAIN_HAND);
            if (!(player.containerMenu instanceof MerchantMenu menu)) throw test.assertionException("No merchant menu");
            int index = menu.getOffers().size() - 1;
            var offer = menu.getOffers().get(index);
            test.assertTrue(offer.getResult().is(platter) && offer.getCostA().is(Items.EMERALD) && offer.getCostA().getCount() == 1,
                    "The fisherman should advertise a one-emerald platter");
            menu.setSelectionHint(index);
            menu.getSlot(0).set(new ItemStack(Items.EMERALD, 5));
            test.assertTrue(menu.quickMoveStack(player, 2).is(platter), "The platter should be available through shift-click");
            test.assertTrue(menu.getSlot(0).getItem().isEmpty() && inventory.getItem(9).isEmpty(),
                    "The bill did not collect emeralds from the payment slot and the backpack");
            test.assertValueEqual(inventory.getItem(35).getCount(), 27, "The remaining bill should collect 37 items");
            test.assertTrue(inventory.getItem(0).is(Items.IRON_SWORD) && player.getOffhandItem().is(Items.SHIELD)
                    && player.getItemBySlot(EquipmentSlot.HEAD).is(Items.IRON_HELMET)
                    && inventory.contains(new ItemStack(platter)), "The bill took protected equipment or the purchased platter");
        } finally {
            player.closeContainer();
            player.discard();
        }
        test.succeed();
    }

    private HumorTradeCheck() {}
}
