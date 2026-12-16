using System.ComponentModel.DataAnnotations;
using System.Text.Json.Serialization;

namespace OrderService.Models;

public sealed class Order
{
    [Required(ErrorMessage = "order_id is required.")]
    [JsonPropertyName("order_id")]
    public string? OrderId { get; init; }

    [Required(ErrorMessage = "customer_id is required.")]
    [JsonPropertyName("customer_id")]
    public string? CustomerId { get; init; }

    [Required(ErrorMessage = "total is required.")]
    [Range(typeof(decimal), "0", "79228162514264337593543950335", ErrorMessage = "total must be nonnegative and within decimal range.")]
    [JsonPropertyName("total")]
    public decimal? Total { get; init; }

    [Required(ErrorMessage = "status is required.")]
    [RegularExpression(@"\A(?:open|pending|closed)\z", ErrorMessage = "status must be open, pending or closed.")]
    [JsonPropertyName("status")]
    public string? Status { get; init; }

    [Required(ErrorMessage = "created_date is required.")]
    [JsonPropertyName("created_date")]
    public DateOnly? CreatedDate { get; init; }
}
