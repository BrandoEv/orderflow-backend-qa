using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using NUnit.Framework;

namespace OrderFlow.Tests;

[TestFixture, NonParallelizable, Category("Backend")]
public class BackendTests
{
    private HttpClient client = null!;
    private const string Admin = "demo-admin", Customer = "demo-customer-101";
    [SetUp] public async Task Setup()
    {
        client = new HttpClient { BaseAddress = new Uri(Environment.GetEnvironmentVariable("BASE_URL") ?? "http://127.0.0.1:8080"), Timeout = TimeSpan.FromSeconds(25) };
        var (code, _) = await Send("POST", "/api/test/reset");
        Assert.That(code, Is.EqualTo(200));
    }
    [TearDown] public void Cleanup() => client.Dispose();
    private async Task<(int,JsonElement)> Send(string method,string path,object? data=null,string token=Admin,string? key=null)
    {
        using var req=new HttpRequestMessage(new HttpMethod(method),path);
        req.Headers.Authorization=new AuthenticationHeaderValue("Bearer",token);
        if(key!=null)req.Headers.Add("Idempotency-Key",key);
        if(data!=null)req.Content=JsonContent.Create(data);
        using var res=await client.SendAsync(req);
        using var body=JsonDocument.Parse(await res.Content.ReadAsStringAsync());
        return ((int)res.StatusCode,body.RootElement.Clone());
    }
    private static object Items(int qty=1)=>new {items=new[]{new {sku="SKU-100",quantity=qty}}};
    [Test, Category("Smoke")]
    public async Task API03_OrderContract()
    {
        var (code, body)=await Send("GET","/api/orders/OF-1001");
        Assert.That(code,Is.EqualTo(200));
        Assert.That(body.GetProperty("total_cents").GetInt32(),Is.EqualTo(15998));
    }
    [Test, Category("Security")]
    public async Task API08_CustomerIsolation()
    {
        var (code,body)=await Send("GET","/api/orders/OF-1002",token:Customer);
        Assert.That(code,Is.EqualTo(403));Assert.That(body.GetProperty("error").GetString(),Is.EqualTo("FORBIDDEN"));
    }
    [Test, Category("Regression")]
    public async Task API14_IdempotentReplay()
    {
        var (a,first)=await Send("POST","/api/orders",Items(),Customer,"csharp-retry");
        var (b,second)=await Send("POST","/api/orders",Items(),Customer,"csharp-retry");
        Assert.That(a,Is.EqualTo(201));Assert.That(b,Is.EqualTo(200));
        Assert.That(second.GetProperty("id").GetString(),Is.EqualTo(first.GetProperty("id").GetString()));
    }
    [Test, Category("Regression")]
    public async Task API17_CancelRestoresInventory()
    {
        var (code,order)=await Send("POST","/api/orders/OF-1001/status",new {status="CANCELLED"},Customer);
        Assert.That(code,Is.EqualTo(200));
        Assert.That(order.GetProperty("status").GetString(),Is.EqualTo("CANCELLED"));
        var (_,products)=await Send("GET","/api/products");
        var product=products.GetProperty("items").EnumerateArray().Single(x=>x.GetProperty("sku").GetString()=="SKU-100");
        Assert.That(product.GetProperty("stock").GetInt32(),Is.EqualTo(19));
    }
    [Test, Category("Regression")]
    public async Task API20_RejectShippedCancellation()
    {
        var (code,body)=await Send("POST","/api/orders/OF-1002/status",new {status="CANCELLED"});
        Assert.That(code,Is.EqualTo(409));Assert.That(body.GetProperty("error").GetString(),Is.EqualTo("INVALID_TRANSITION"));
    }
    [TestCase(0),TestCase(101)]
    public async Task API10_InvalidQuantity(int quantity)
    {
        var (code,body)=await Send("POST","/api/orders",Items(quantity),Customer,"boundary");
        Assert.That(code,Is.EqualTo(400));Assert.That(body.GetProperty("error").GetString(),Is.EqualTo("INVALID_ITEMS"));
    }
    [Test, Category("Regression")]
    public async Task ES10_CancelIndexSync()
    {
        var (code,_)=await Send("POST","/api/orders/OF-1001/status",new {status="CANCELLED"},Customer);
        Assert.That(code,Is.EqualTo(200));
        var (_,body)=await Send("GET","/api/search?status=CANCELLED");
        Assert.That(body.GetProperty("items").EnumerateArray().Select(x=>x.GetProperty("id").GetString()),Does.Contain("OF-1001"));
    }
}
