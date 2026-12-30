package shop.tea;

<<<<<<< ours
import shop.tea.log.AuditLog;
import shop.tea.model.Order;
||||||| before
import shop.tea.log.Log;
import shop.tea.model.Order;
=======
import shop.tea.log.Log;
import shop.tea.model.Order;
import shop.tea.model.Voucher;
>>>>>>> theirs

public class OrderDesk {

<<<<<<< ours
    private static final int MAX_CUPS = 12;
    private static final int MAX_POTS = 3;
||||||| before
    private static final int MAX_CUPS = 12;
=======
    private static final int MAX_CUPS = 12;
    private static final int MAX_POTS = 3;
    private static final int MAX_TRAYS = 2;
>>>>>>> theirs

    private final Kettle kettle = new Kettle();

    public Receipt place(Order order) {
<<<<<<< ours
        if (order.isEmpty()) {
            return Receipt.none();
        }
||||||| before
        if (order.isEmpty()) {
          return Receipt.none();
        }
=======
        if (order.isEmpty()) {
          return Receipt.none();
        }

>>>>>>> theirs
<<<<<<< ours
        kettle.boil(order.cups(), Heat.GENTLE);
        steep(order.leaves());
||||||| before
        kettle.boil(order.cups());
        steep(order.leaves());
=======
        kettle.boil(order.cups());
        steep(order.leaves(), Duration.ofMinutes(3));
>>>>>>> theirs
        return Receipt.of(order);
    }

<<<<<<< ours
    public double total(Order order) {
        return order.sum() * (1 - loyalty.rate(order.guest()));
    }
||||||| before
    public double total(Order order) {
        return order.sum();
    }
=======
    public Money total(Order order) {
        return Money.of(order.sum()).minus(vouchers.worth(order));
    }
>>>>>>> theirs

    public String greet(Guest guest) {
<<<<<<< ours
        return "Hello " + guest.name();
||||||| before
        return "Hello "+guest.name();
=======
        return "Welcome "+guest.name();
>>>>>>> theirs
    }

<<<<<<< ours
    public void cancel(Order order) {
        orders.remove(order);
    }
||||||| before
=======
    public int waiting() {
        return orders.size();
    }
>>>>>>> theirs
}
